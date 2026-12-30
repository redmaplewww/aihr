# TRACE: M2-FN-04 / M2-DES-04 / M2-IMPL-04 / M2-DEMO-04 -> docs/modules/M2-ingestion-redaction/functional.md
"""双态隐私脱敏（IdentityVault 与 BlindEvalView 严格物理分离）及回邮原文逐字核验。"""

from __future__ import annotations

import re

from aihr.kernel.envelopes import BlindEvalViewData, IdentityVaultData

from .parser import RawParseResult

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?86[-\s]?)?1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}(?!\d)")
_ID_CARD_RE = re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")
_NAME_LINE_RE = re.compile(r"(?:姓\s*名|Name)\s*[:：]\s*([^\s,，;；|｜]{2,12})", re.IGNORECASE)
_GENDER_AGE_RE = re.compile(r"(?:性\s*别\s*[:：]\s*[男女]|年\s*龄\s*[:：]\s*\d{2}\s*岁?|[男女]\s*[|｜/]\s*\d{2}\s*岁|\b\d{2}\s*岁\b)")
_TIME_SPAN_RE = re.compile(r"(?:20\d{2}[./\-年]\d{1,2}月?(?:\s*[-~至到]\s*(?:20\d{2}[./\-年]\d{1,2}月?|至今|现在))?)")
_REPO_URL_RE = re.compile(r"https?://(?:github|gitlab|gitee)\.com/[A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-]+", re.IGNORECASE)
_BG_CUE_RE = re.compile(
    r"(应届|在校|毕业|本科|硕士|博士|学历|实习|全职|兼职|独立开发|独立自研|主导|核心负责|参与|团队|人规模|内部工具|生产环境|日活|DAU|QPS|TPS|内网|金融|医疗|政企)",
    re.IGNORECASE,
)


def _extract_anonymized_background_cues(redacted_text: str, *, max_cues: int = 12) -> list[str]:
    """从已完成实名脱敏的盲评正文中提取资历阶段、经历性质与业务体量线索（零 PII）。"""
    cues: list[str] = []
    for raw_line in (redacted_text or "").splitlines():
        ln = raw_line.strip().lstrip("-*•#0123456789.、 ").strip()
        if len(ln) < 6:
            continue
        if _BG_CUE_RE.search(ln) or _TIME_SPAN_RE.search(ln):
            snippet = ln[:160]
            if snippet not in cues:
                cues.append(snippet)
        if len(cues) >= max_cues:
            break
    return cues


def build_dual_views_and_verify_email(
    candidate_id: str,
    raw: RawParseResult,
    submitted_email: str | None = None,
    submitted_name: str | None = None,
) -> tuple[IdentityVaultData, BlindEvalViewData]:
    """拆分实名隐私保险箱与盲评正文，保留时间跨度与公开代码仓 URL。"""
    text = raw.visible_text or ""

    found_emails = [e.strip() for e in _EMAIL_RE.findall(text)]
    found_email_set = {e.lower() for e in found_emails}
    primary_email = (submitted_email or "").strip() or (found_emails[0] if found_emails else "")

    email_verified = False
    verify_reason = "未提供或原文未检测到邮箱"
    if primary_email:
        if not _EMAIL_RE.fullmatch(primary_email):
            email_verified = False
            verify_reason = "提交邮箱格式非法，已阻断自动发信待人工核对"
        elif primary_email.lower() in found_email_set:
            email_verified = True
            verify_reason = "邮箱已在简历可见原文中精确命中"
        else:
            email_verified = False
            verify_reason = "提交邮箱未在简历可见原文中出现，已阻断自动发信待人工核对"

    name_match = _NAME_LINE_RE.search(text)
    raw_name = (submitted_name or "").strip() or (name_match.group(1).strip() if name_match else "")

    # 提取结构化非 PII 锚点供下游 M3/M4 核验
    time_spans = list(dict.fromkeys(m.group(0).strip() for m in _TIME_SPAN_RE.finditer(text)))
    repo_urls = list(dict.fromkeys(m.group(0).rstrip(".,;)") for m in _REPO_URL_RE.finditer(text)))

    # 构建盲评正文：彻底抹除姓名、手机、邮箱、身份证与性别/年龄
    redacted = text
    redacted = _EMAIL_RE.sub("[邮箱已隐藏]", redacted)
    redacted = _PHONE_RE.sub("[手机已隐藏]", redacted)
    redacted = _ID_CARD_RE.sub("[证件号已隐藏]", redacted)
    redacted = _GENDER_AGE_RE.sub("[个人特征已隐藏]", redacted)
    if raw_name and len(raw_name) >= 2:
        redacted = redacted.replace(raw_name, f"[候选人-{candidate_id[-4:]}]")
    redacted = _NAME_LINE_RE.sub(f"姓名：[候选人-{candidate_id[-4:]}]", redacted)

    vault = IdentityVaultData(
        raw_name=raw_name,
        raw_email=primary_email,
        email_verified=email_verified,
        verification_reason=verify_reason,
    )
    background_cues = _extract_anonymized_background_cues(redacted)
    blind = BlindEvalViewData(
        redacted_text=redacted,
        time_spans=time_spans,
        repo_urls=repo_urls,
        background_cues=background_cues,
    )
    return vault, blind
