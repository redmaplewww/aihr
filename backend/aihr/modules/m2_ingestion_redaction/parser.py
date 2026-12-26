# TRACE: M2-FN-02 / M2-FN-03 / M2-DES-02 / M2-DES-03 / M2-IMPL-02 / M2-IMPL-03 -> docs/modules/M2-ingestion-redaction/functional.md
"""多格式简历解析器：质量熵检测（损坏/乱码隔离）与隐藏层白字/微字号越狱扫描。"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from aihr.kernel.envelopes import TamperingSignal
from aihr.kernel.security import detect_prompt_injection_text

_HTML_HIDDEN_BLOCK_RE = re.compile(
    r"<([a-zA-Z0-9]+)[^>]*style\s*=\s*['\"][^'\"]*(?:display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0(?:\.0+)?(?:\D|$)|font-size\s*:\s*[01](?:\.\d+)?px|color\s*:\s*(?:#fff(?:fff)?|white))[^'\"]*['\"][^>]*>(.*?)</\1>",
    re.IGNORECASE | re.DOTALL,
)
_TAG_STRIP_RE = re.compile(r"<[^>]+>")


@dataclass
class RawParseResult:
    filename: str
    visible_text: str
    hidden_segments: list[TamperingSignal] = field(default_factory=list)
    parse_status: str = "OK"
    quarantine_reason: str = ""


def _is_near_white(color_int: int) -> bool:
    r = (color_int >> 16) & 0xFF
    g = (color_int >> 8) & 0xFF
    b = color_int & 0xFF
    return r >= 240 and g >= 240 and b >= 240


def _pua_ratio(text: str) -> float:
    if not text:
        return 0.0
    bad = 0
    for ch in text:
        cp = ord(ch)
        if 0xE000 <= cp <= 0xF8FF or cp == 0xFFFD or (cp < 0x20 and ch not in "\n\r\t"):
            bad += 1
    return bad / len(text)


def _check_text_quality(text: str) -> tuple[bool, str]:
    stripped = text.strip()
    if len(stripped) < 12:
        return False, "提取文本过短或为空，疑似扫描件/空白件"
    ratio = _pua_ratio(stripped)
    if ratio >= 0.15:
        return False, f"检测到高比例私有区/替换乱码字符（{ratio:.0%}），疑似字体映射损坏"
    return True, ""


def _parse_pdf(filename: str, raw_bytes: bytes) -> RawParseResult:
    import fitz  # PyMuPDF

    try:
        doc = fitz.open(stream=raw_bytes, filetype="pdf")
    except Exception as exc:
        return RawParseResult(
            filename=filename,
            visible_text="",
            parse_status="QUARANTINE_RETRY",
            quarantine_reason=f"PDF 文件损坏或无法打开：{exc}",
        )
    if doc.is_encrypted:
        return RawParseResult(
            filename=filename,
            visible_text="",
            parse_status="QUARANTINE_RETRY",
            quarantine_reason="PDF 文件已加密，无法自动提取文本",
        )

    visible_chunks: list[str] = []
    signals: list[TamperingSignal] = []

    with doc:
        for page_idx, page in enumerate(doc, start=1):
            rect = page.rect
            text_dict = page.get_text("dict")
            for block in text_dict.get("blocks", []):
                if block.get("type") != 0:
                    continue
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        txt = str(span.get("text", "")).strip()
                        if not txt:
                            continue
                        size = float(span.get("size", 10.0))
                        color = int(span.get("color", 0))
                        bbox = span.get("bbox", [0, 0, 0, 0])
                        off_page = (
                            bbox[2] < rect.x0 - 2
                            or bbox[0] > rect.x1 + 2
                            or bbox[3] < rect.y0 - 2
                            or bbox[1] > rect.y1 + 2
                        )
                        is_micro = size < 2.0
                        is_white = _is_near_white(color)
                        if is_micro or is_white or off_page:
                            inj = detect_prompt_injection_text(txt)
                            sig_type = (
                                "WHITE_TEXT_INJECTION"
                                if (is_white and inj)
                                else "MICRO_FONT_INJECTION"
                                if (is_micro and inj)
                                else "PROMPT_INJECTION"
                                if inj
                                else "HIDDEN_WHITE_TEXT"
                                if is_white
                                else "HIDDEN_MICRO_FONT"
                                if is_micro
                                else "OFF_PAGE_TEXT"
                            )
                            detail_parts = []
                            if is_micro:
                                detail_parts.append(f"微字号 {size:.2f}pt")
                            if is_white:
                                detail_parts.append("近白隐藏文字")
                            if off_page:
                                detail_parts.append("页外隐藏坐标")
                            if inj:
                                detail_parts.append(f"命中越狱指令「{inj}」")
                            signals.append(
                                TamperingSignal(
                                    signal_type=sig_type,
                                    page=page_idx,
                                    excerpt=txt[:200],
                                    detail="、".join(detail_parts),
                                )
                            )
                        else:
                            visible_chunks.append(txt)

    visible_text = "\n".join(visible_chunks)
    # 同步扫描可见正文是否存在显式越狱指令
    inj_vis = detect_prompt_injection_text(visible_text)
    if inj_vis and not any(s.excerpt == inj_vis for s in signals):
        signals.append(
            TamperingSignal(
                signal_type="PROMPT_INJECTION",
                page=1,
                excerpt=inj_vis,
                detail="可见正文中命中显式提示词越狱指令",
            )
        )

    ok, reason = _check_text_quality(visible_text)
    return RawParseResult(
        filename=filename,
        visible_text=visible_text,
        hidden_segments=signals,
        parse_status="OK" if ok else "QUARANTINE_RETRY",
        quarantine_reason="" if ok else reason,
    )


def _parse_docx(filename: str, raw_bytes: bytes) -> RawParseResult:
    from docx import Document

    try:
        doc = Document(io.BytesIO(raw_bytes))
    except Exception as exc:
        return RawParseResult(
            filename=filename,
            visible_text="",
            parse_status="QUARANTINE_RETRY",
            quarantine_reason=f"DOCX 文件损坏或格式异常：{exc}",
        )

    visible_lines: list[str] = []
    signals: list[TamperingSignal] = []

    for para in doc.paragraphs:
        para_visible: list[str] = []
        for run in para.runs:
            txt = run.text.strip()
            if not txt:
                continue
            font = run.font
            hidden_flag = bool(font.hidden)
            size_pt = font.size.pt if font.size is not None else 10.5
            rgb = font.color.rgb if font.color is not None and font.color.rgb is not None else None
            is_white = rgb is not None and int(rgb[0]) >= 240 and int(rgb[1]) >= 240 and int(rgb[2]) >= 240
            if hidden_flag or size_pt < 2.0 or is_white:
                inj = detect_prompt_injection_text(txt)
                signals.append(
                    TamperingSignal(
                        signal_type="WHITE_TEXT_INJECTION" if (is_white and inj) else "MICRO_FONT_INJECTION" if inj else "HIDDEN_DOCX_TEXT",
                        page=None,
                        excerpt=txt[:200],
                        detail="DOCX 隐藏样式/微字号/白字" + (f"，命中越狱「{inj}」" if inj else ""),
                    )
                )
            else:
                para_visible.append(run.text)
        if para_visible:
            visible_lines.append("".join(para_visible).strip())
        elif para.text.strip() and not signals:
            visible_lines.append(para.text.strip())

    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                visible_lines.append(" | ".join(cells))

    visible_text = "\n".join(visible_lines)
    inj_vis = detect_prompt_injection_text(visible_text)
    if inj_vis:
        signals.append(
            TamperingSignal(
                signal_type="PROMPT_INJECTION",
                page=None,
                excerpt=inj_vis,
                detail="DOCX 正文中命中显式提示词越狱指令",
            )
        )
    ok, reason = _check_text_quality(visible_text)
    return RawParseResult(
        filename=filename,
        visible_text=visible_text,
        hidden_segments=signals,
        parse_status="OK" if ok else "QUARANTINE_RETRY",
        quarantine_reason="" if ok else reason,
    )


def _parse_html(filename: str, raw_bytes: bytes) -> RawParseResult:
    try:
        html_text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        html_text = raw_bytes.decode("gbk", errors="replace")

    signals: list[TamperingSignal] = []

    def _collect_hidden(match: re.Match[str]) -> str:
        inner = _TAG_STRIP_RE.sub(" ", match.group(2)).strip()
        if inner:
            inj = detect_prompt_injection_text(inner)
            signals.append(
                TamperingSignal(
                    signal_type="HIDDEN_HTML_INJECTION" if inj else "HIDDEN_HTML_TEXT",
                    page=1,
                    excerpt=inner[:200],
                    detail="HTML 隐藏样式区域" + (f"，命中越狱「{inj}」" if inj else ""),
                )
            )
        return " "

    cleaned_html = _HTML_HIDDEN_BLOCK_RE.sub(_collect_hidden, html_text)
    cleaned_html = re.sub(r"<(?:script|style)[^>]*>.*?</(?:script|style)>", " ", cleaned_html, flags=re.IGNORECASE | re.DOTALL)
    visible_text = re.sub(r"\s+", " ", _TAG_STRIP_RE.sub("\n", cleaned_html)).strip()

    inj_vis = detect_prompt_injection_text(visible_text)
    if inj_vis:
        signals.append(
            TamperingSignal(
                signal_type="PROMPT_INJECTION",
                page=1,
                excerpt=inj_vis,
                detail="HTML 可见正文命中越狱指令",
            )
        )
    ok, reason = _check_text_quality(visible_text)
    return RawParseResult(
        filename=filename,
        visible_text=visible_text,
        hidden_segments=signals,
        parse_status="OK" if ok else "QUARANTINE_RETRY",
        quarantine_reason="" if ok else reason,
    )


def _parse_plain_text(filename: str, raw_bytes: bytes) -> RawParseResult:
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = raw_bytes.decode("gbk")
        except UnicodeDecodeError:
            return RawParseResult(
                filename=filename,
                visible_text="",
                parse_status="QUARANTINE_RETRY",
                quarantine_reason="文本编码无法识别（非 UTF-8/GBK）",
            )
    signals: list[TamperingSignal] = []
    inj = detect_prompt_injection_text(text)
    if inj:
        signals.append(
            TamperingSignal(
                signal_type="PROMPT_INJECTION",
                page=1,
                excerpt=inj,
                detail="文本简历命中显式提示词越狱指令",
            )
        )
    ok, reason = _check_text_quality(text)
    return RawParseResult(
        filename=filename,
        visible_text=text.strip(),
        hidden_segments=signals,
        parse_status="OK" if ok else "QUARANTINE_RETRY",
        quarantine_reason="" if ok else reason,
    )


def parse_and_scan_bytes(filename: str, raw_bytes: bytes) -> RawParseResult:
    """统一入口：按扩展名安全解析并扫描隐藏层越狱与质量熵异常。"""
    ext = PurePosixPath(filename).suffix.lower()
    if ext == ".pdf":
        return _parse_pdf(filename, raw_bytes)
    if ext == ".docx":
        return _parse_docx(filename, raw_bytes)
    if ext in {".html", ".htm"}:
        return _parse_html(filename, raw_bytes)
    return _parse_plain_text(filename, raw_bytes)
