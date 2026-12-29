# TRACE: M0-FN-03 / M0-DES-03 / M0-IMPL-03 / M0-DEMO-02 -> docs/modules/M0-kernel-studio/functional.md
"""OpenAI 兼容大模型网关与严格按 HTTP status_code 分类的错误判定器。"""

from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*([\s\S]*?)\s*```\s*$", re.IGNORECASE)


def _parse_json_object(content: str) -> dict[str, Any]:
    """容错解析模型 JSON 对象（剥离可选 Markdown 围栏或前后说明文字）。"""
    raw = (content or "").strip()
    m = _FENCE_RE.match(raw)
    if m:
        raw = m.group(1).strip()
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start == -1 or end <= start:
            raise
        parsed = json.loads(raw[start : end + 1])
    if not isinstance(parsed, dict):
        raise ValueError(f"期望返回 JSON 对象，实际为 {type(parsed).__name__}")
    return parsed


class LLMGatewayError(Exception):
    """大模型网关异常基类。"""


class LLMTransientError(LLMGatewayError):
    """瞬态限流/服务不可用/超时错误（必须停驻 QUARANTINE_RETRY，严禁塌缩低分或降级正则）。"""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class LLMContractError(LLMGatewayError):
    """确定性契约/鉴权/参数错误（400/401/403/404/422）。"""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def classify_httpx_error(exc: Exception) -> LLMTransientError | LLMContractError:
    """严格读取 HTTP status_code 或异常类型分类，严禁使用 `'503' in str(exc)` 子串误判。"""
    if isinstance(
        exc,
        (
            httpx.TimeoutException,
            httpx.ConnectError,
            httpx.NetworkError,
            httpx.RemoteProtocolError,
            httpx.ProtocolError,
        ),
    ):
        return LLMTransientError(f"模型网关网络或超时异常：{type(exc).__name__}", status_code=None)
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        if code == 429 or 500 <= code <= 599:
            return LLMTransientError(f"模型网关瞬态故障（HTTP {code}）", status_code=code)
        return LLMContractError(f"模型请求契约或鉴权错误（HTTP {code}）", status_code=code)
    return LLMContractError(f"非瞬态模型调用异常：{type(exc).__name__}: {exc}", status_code=None)


class OpenAICompatibleGateway:
    """统一封装 Chat Completions 调用，支持无密钥诚实停驻与测试注入自定义 transport。"""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "",
        timeout_seconds: float | None = None,
        trust_env: bool = False,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.api_key = api_key.strip()
        self.base_url = base_url.rstrip("/")
        self.model = model.strip()
        self.timeout_seconds = (
            float(timeout_seconds)
            if timeout_seconds is not None
            else float(os.environ.get("AIHR_LLM_TIMEOUT_SECONDS", "120.0"))
        )
        self.trust_env = trust_env
        self._transport = transport

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.model)

    def chat_json(
        self,
        system_prompt: str,
        user_payload: str,
        *,
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        if not self.is_configured:
            raise LLMTransientError("大模型 API Key 或模型名尚未配置，已暂停等待配置后重试", status_code=None)
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        body: dict[str, Any] = {
            "model": self.model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_payload},
            ],
        }
        timeout = httpx.Timeout(connect=15.0, read=self.timeout_seconds, write=30.0, pool=15.0)
        try:
            with httpx.Client(
                timeout=timeout,
                transport=self._transport,
                trust_env=self.trust_env,
            ) as client:
                if self._transport is not None:
                    resp = client.post(url, headers=headers, json=body)
                    resp.raise_for_status()
                    data = resp.json()
                    content = data["choices"][0]["message"]["content"]
                else:
                    stream_body = {**body, "stream": True}
                    with client.stream("POST", url, headers=headers, json=stream_body) as resp:
                        if resp.status_code >= 400:
                            resp.read()
                            resp.raise_for_status()
                        ctype = (resp.headers.get("content-type") or "").lower()
                        if "text/event-stream" not in ctype:
                            raw_bytes = resp.read()
                            data = json.loads(raw_bytes.decode("utf-8"))
                            content = data["choices"][0]["message"]["content"]
                        else:
                            content_parts: list[str] = []
                            for raw_line in resp.iter_lines():
                                line = raw_line.strip()
                                if not line or not line.startswith("data:"):
                                    continue
                                payload_str = line[5:].strip()
                                if payload_str == "[DONE]":
                                    break
                                chunk = json.loads(payload_str)
                                choices = chunk.get("choices") or []
                                if choices:
                                    delta = choices[0].get("delta") or {}
                                    piece = delta.get("content")
                                    if piece:
                                        content_parts.append(str(piece))
                            content = "".join(content_parts)
        except Exception as exc:
            raise classify_httpx_error(exc) from exc

        try:
            return _parse_json_object(content)
        except Exception as exc:
            raise LLMContractError(f"模型未返回合法 JSON 对象：{exc}") from exc
