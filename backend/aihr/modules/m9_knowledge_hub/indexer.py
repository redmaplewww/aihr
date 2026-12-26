# TRACE: M9-FN-01 / M9-DES-01 / M9-IMPL-01 -> docs/modules/M9-knowledge-hub/functional.md
"""M9 零 PII 强校验拦截、去标题骨架分词与项目切片提取。"""

from __future__ import annotations

import hashlib
import re
from collections import Counter

_PHONE_RE = re.compile(r"(?<!\d)(?:\+?86[-\s]?)?1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}(?!\d)")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_ID_CARD_RE = re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")
_STOPWORDS = {
    "的", "了", "和", "与", "在", "对", "为", "是", "及", "并", "等", "支持", "实现", "负责", "使用", "基于", "进行", "通过",
    "项目", "系统", "平台", "应用", "功能", "模块", "开发", "设计", "搭建", "优化", "提升", "降低", "the", "and", "for", "with",
}
_TOKEN_RE = re.compile(r"[a-zA-Z0-9_+#.\-]{2,}|[\u4e00-\u9fff]{2,}")


class PIIViolationError(ValueError):
    """知识库拒绝接收含明文手机号/邮箱/身份证的未脱敏文本（HTTP 422）。"""


def assert_deidentified_text(text: str) -> None:
    if _PHONE_RE.search(text):
        raise PIIViolationError("知识库拒收：检测到未脱敏明文手机号，请先经 M2 脱敏")
    if _EMAIL_RE.search(text):
        raise PIIViolationError("知识库拒收：检测到未脱敏明文邮箱地址，请先经 M2 脱敏")
    if _ID_CARD_RE.search(text):
        raise PIIViolationError("知识库拒收：检测到未脱敏身份证号")


def extract_skeleton_tokens(text: str) -> list[str]:
    """提取去停用词与中文二元切词的骨架词，用于跨换壳相似召回。"""
    raw_tokens: list[str] = []
    for match in _TOKEN_RE.findall(text.lower()):
        if match in _STOPWORDS:
            continue
        if re.fullmatch(r"[\u4e00-\u9fff]{4,}", match):
            # 中文长串切二元/三元，提高换词壳召回能力
            for i in range(len(match) - 1):
                bi = match[i : i + 2]
                if bi not in _STOPWORDS:
                    raw_tokens.append(bi)
        else:
            raw_tokens.append(match)
    return raw_tokens


def compute_skeleton_signature(tokens: list[str], top_n: int = 12) -> str:
    if not tokens:
        return "empty"
    most_common = [w for w, _ in Counter(tokens).most_common(top_n)]
    return "|".join(sorted(most_common))


def chunk_document(text: str, max_chars: int = 380) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n{2,}|(?=\n#{1,3}\s)", text) if p.strip()]
    if not paragraphs:
        return [text.strip()] if text.strip() else []
    chunks: list[str] = []
    buf = ""
    for para in paragraphs:
        if len(buf) + len(para) + 1 <= max_chars:
            buf = f"{buf}\n{para}".strip()
        else:
            if buf:
                chunks.append(buf)
            if len(para) <= max_chars:
                buf = para
            else:
                for idx in range(0, len(para), max_chars):
                    chunks.append(para[idx : idx + max_chars])
                buf = ""
    if buf:
        chunks.append(buf)
    return chunks


def digest_content(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
