# TRACE: M3-FN-06 / M3-DES-06 / M3-IMPL-06 / M3-DEMO-04 -> docs/modules/M3-static-forensics/functional.md
"""独立盲盒真实用户测试 Agent（绑定 PRM-004，物理禁止读取 README/文档/源码）。"""

from __future__ import annotations

import json
from typing import Any

from aihr.kernel.envelopes import DockerBlindUxReport
from aihr.kernel.llm_gateway import LLMGatewayError, LLMTransientError, OpenAICompatibleGateway

from .prompts import M3_BLIND_UX_SYSTEM_PROMPT

_FORBIDDEN_DOC_KEYS = {"readme", "readme_text", "source_code", "docs", "design_doc", "functional_doc", "repo_files"}


def _sanitize_blackbox_observations(observations: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """物理剔除一切可能泄露源码/文档/README 的字段，确保纯黑盒盲测。"""
    clean: dict[str, Any] = {}
    leaked_found = False
    for k, v in observations.items():
        if k.lower() in _FORBIDDEN_DOC_KEYS:
            leaked_found = True
            continue
        clean[k] = v
    return clean, not leaked_found


class BlindUserTestAgent:
    """以首次使用普通用户身份执行纯黑盒体验评测；零文档/零源码访问。"""

    def __init__(self, gateway: OpenAICompatibleGateway) -> None:
        self.gateway = gateway

    def build_user_prompt(self, blackbox_observations: dict[str, Any]) -> tuple[str, bool]:
        sanitized, clean_verified = _sanitize_blackbox_observations(blackbox_observations)
        payload = (
            "以下是你在完全没看过任何文档、说明书和源代码的情况下，首次操作该软件看到的真实界面/交互反馈：\n"
            f"{json.dumps(sanitized, ensure_ascii=False, indent=2)}\n"
            "请以普通真实用户视角完成五维打分与问题记录。"
        )
        return payload, clean_verified

    def evaluate(
        self,
        *,
        boot_status: str,
        blackbox_observations: dict[str, Any],
        user_trace: list[dict[str, Any]] | None = None,
        screenshots: list[str] | None = None,
    ) -> DockerBlindUxReport:
        if boot_status in {"SKIPPED_NO_REPO", "NOT_RUN"}:
            return DockerBlindUxReport(
                boot_status=boot_status,
                docs_blocked_verified=True,
                user_trace=list(user_trace or []),
                screenshots=list(screenshots or []),
                found_bugs=[],
            )
        if boot_status in {"DOCKER_UNAVAILABLE", "BUILD_FAILED", "BOOT_TIMEOUT", "BOOT_ERROR"}:
            return DockerBlindUxReport(
                boot_status=boot_status,
                docs_blocked_verified=True,
                user_trace=list(user_trace or []),
                screenshots=list(screenshots or []),
                found_bugs=[f"容器实测未成功启动（状态={boot_status}）"],
            )

        user_prompt, clean_verified = self.build_user_prompt(blackbox_observations)
        # BND-005：严格通过 LLM 评审产品体验；网关不可用时如实上抛瞬态错误，绝不编造假评分
        try:
            data = self.gateway.chat_json(M3_BLIND_UX_SYSTEM_PROMPT, user_prompt, temperature=0.2)
        except LLMTransientError:
            raise
        except LLMGatewayError as exc:
            return DockerBlindUxReport(
                boot_status="UX_AGENT_CONTRACT_ERROR",
                docs_blocked_verified=clean_verified,
                user_trace=list(user_trace or []),
                screenshots=list(screenshots or []),
                found_bugs=[f"盲盒测试 Agent 输出解析异常：{exc}"],
            )

        def _clamp(val: Any) -> float:
            try:
                return round(max(0.0, min(100.0, float(val))), 1)
            except (TypeError, ValueError):
                return 0.0

        return DockerBlindUxReport(
            boot_status=boot_status,
            docs_blocked_verified=clean_verified,
            journey_score=_clamp(data.get("journey_score")),
            logic_score=_clamp(data.get("logic_score")),
            ux_score=_clamp(data.get("ux_score")),
            error_recovery_score=_clamp(data.get("error_recovery_score")),
            completeness_score=_clamp(data.get("completeness_score")),
            user_trace=list(user_trace or []),
            screenshots=list(screenshots or []),
            found_bugs=[str(b) for b in data.get("found_bugs", [])],
        )
