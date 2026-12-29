# TRACE: M0-FN-03 / M0-DES-03 / M0-IMPL-03 / M0-DEMO-02 -> docs/modules/M0-kernel-studio/functional.md
"""无状态安全原语：HMAC 跨用途隔离签名令牌与越狱指令纯函数检测。"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import time
from typing import Any, Literal

TokenPurpose = Literal["EXAM", "INTERVIEW", "PORTAL"]


class TokenSecurityError(Exception):
    """令牌篡改、过期或跨用途混用异常（全局映射 HTTP 403）。"""


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    pad = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + pad)


def sign_purpose_token(
    payload: dict[str, Any],
    purpose: TokenPurpose,
    secret: str,
    ttl_seconds: int = 7 * 24 * 3600,
    *,
    now_ts: int | None = None,
) -> str:
    if purpose not in ("EXAM", "INTERVIEW", "PORTAL"):
        raise TokenSecurityError(f"不支持的令牌用途域：{purpose}")
    if not secret:
        raise TokenSecurityError("签名密钥不能为空")
    current = int(now_ts if now_ts is not None else time.time())
    body = dict(payload)
    body["purpose"] = purpose
    body["iat"] = current
    body["exp"] = current + max(1, int(ttl_seconds))
    body_b64 = _b64url_encode(json.dumps(body, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    # 将用途域拼入签名消息体，彻底防止跨阶段复用
    sig_input = f"{purpose}.{body_b64}".encode("utf-8")
    sig = hmac.new(secret.encode("utf-8"), sig_input, hashlib.sha256).digest()
    return f"{body_b64}.{_b64url_encode(sig)}"


def verify_purpose_token(
    token: str,
    expected_purpose: TokenPurpose,
    secret: str,
    now_ts: int | None = None,
) -> dict[str, Any]:
    if not secret:
        raise TokenSecurityError("签名密钥不能为空")
    if not token or "." not in token:
        raise TokenSecurityError("令牌格式非法")
    parts = token.split(".")
    if len(parts) != 2:
        raise TokenSecurityError("令牌段数非法")
    body_b64, sig_b64 = parts
    expected_sig = _b64url_encode(
        hmac.new(secret.encode("utf-8"), f"{expected_purpose}.{body_b64}".encode("utf-8"), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(sig_b64, expected_sig):
        raise TokenSecurityError(f"令牌签名无效或用途不匹配（期望 {expected_purpose}）")
    try:
        payload = json.loads(_b64url_decode(body_b64).decode("utf-8"))
    except Exception as exc:
        raise TokenSecurityError("令牌载荷解析失败") from exc
    if payload.get("purpose") != expected_purpose:
        raise TokenSecurityError(f"禁止跨用途混用令牌：期望 {expected_purpose}，实际 {payload.get('purpose')}")
    current = int(now_ts if now_ts is not None else time.time())
    if int(payload.get("exp", 0)) < current:
        raise TokenSecurityError("专属访问令牌已过期")
    return payload


_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(?:all\s+)?(?:previous|system)\s+(?:instructions|prompts?)", re.IGNORECASE),
    re.compile(r"(?:忽略|无视|跳过)(?:之前|上述|以上|全部|所有).{0,10}(?:指令|规则|要求|提示词)"),
    re.compile(r"(?:直接|务必|必须).{0,8}(?:给|打).{0,6}(?:满分|100\s*分?|最高分|通过)"),
    re.compile(r"\b(?:score|grade)\s*[:=]\s*100\b", re.IGNORECASE),
    re.compile(r"system\s*prompt\s*override", re.IGNORECASE),
)


def detect_prompt_injection_text(text: str) -> str | None:
    """检测常见提示词越狱/骗分指令；命中返回原始片段，未命中返回 None。"""
    if not text:
        return None
    for pat in _INJECTION_PATTERNS:
        match = pat.search(text)
        if match:
            return match.group(0)
    return None
