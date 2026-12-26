# TRACE: M1-FN-03 / M1-DES-03 / M1-IMPL-03 / M1-DEMO-03 -> docs/modules/M1-blueprint-gates/functional.md
"""确定性硬淘汰门禁规则注册表（严格仅限客观确定性事实，严禁混入启发式疑点）。"""

from __future__ import annotations

from typing import Protocol

from aihr.kernel.envelopes import BlueprintSnapshot, HardGateCheckInput, HardGateHit


class HardGateRuleProtocol(Protocol):
    rule_id: str
    title: str
    description: str

    def check(self, snapshot: BlueprintSnapshot, gate_input: HardGateCheckInput) -> HardGateHit | None: ...


class PromptInjectionGateRule:
    rule_id = "GATE_PROMPT_INJECTION"
    title = "隐藏越狱与骗分指令"
    description = "当 M2 扫描确认存在隐藏层白字/微字号或显式提示词越狱攻击指令时触发硬淘汰。"

    def check(self, _snapshot: BlueprintSnapshot, gate_input: HardGateCheckInput) -> HardGateHit | None:
        injection_signals = [
            s
            for s in gate_input.tampering_signals
            if s.signal_type in {"PROMPT_INJECTION", "WHITE_TEXT_INJECTION", "MICRO_FONT_INJECTION", "HIDDEN_HTML_INJECTION"}
            or "注入" in s.detail
            or "越狱" in s.detail
            or "ignore" in s.excerpt.lower()
            or "满分" in s.excerpt
        ]
        if not injection_signals:
            return None
        first = injection_signals[0]
        return HardGateHit(
            rule_id=self.rule_id,
            reason="检测到简历存在隐藏层提示词注入/骗分作弊指令",
            evidence=f"类型={first.signal_type} 页码={first.page or '-'} 摘录={first.excerpt[:120]}",
        )


class BlueprintHardReqGateRule:
    rule_id = "GATE_BLUEPRINT_HARD_REQ"
    title = "岗位硬性底线未满足"
    description = "仅当明确客观的硬性资格条件被确认未满足时触发（启发式评分与无公开仓库绝不触发）。"

    def check(self, snapshot: BlueprintSnapshot, gate_input: HardGateCheckInput) -> HardGateHit | None:
        if not gate_input.unmet_hard_requirements:
            return None
        items = [x.strip() for x in gate_input.unmet_hard_requirements if x and x.strip()]
        if not items:
            return None
        return HardGateHit(
            rule_id=self.rule_id,
            reason=f"未满足岗位「{snapshot.title}」的硬性底线条件",
            evidence="；".join(items[:5]),
        )


class ExamExpiredGateRule:
    rule_id = "GATE_EXAM_EXPIRED"
    title = "笔试逾期未交卷"
    description = "仅当专属笔试链接过期且候选人未在有效期内提交答卷时触发。"

    def check(self, _snapshot: BlueprintSnapshot, gate_input: HardGateCheckInput) -> HardGateHit | None:
        if not gate_input.exam_expired:
            return None
        return HardGateHit(
            rule_id=self.rule_id,
            reason="笔试链接已过截止有效期且未交卷",
            evidence=f"candidate_id={gate_input.candidate_id}",
        )


class HardGateRegistry:
    """可插拔确定性硬淘汰规则集，经 M0 HardGateEvaluatorPort 暴露给下游 M4/M6。"""

    def __init__(self, rules: list[HardGateRuleProtocol] | None = None) -> None:
        self._rules: list[HardGateRuleProtocol] = list(
            rules
            if rules is not None
            else [
                PromptInjectionGateRule(),
                BlueprintHardReqGateRule(),
                ExamExpiredGateRule(),
            ]
        )

    def register(self, rule: HardGateRuleProtocol) -> None:
        self._rules.append(rule)

    def list_metadata(self) -> list[dict[str, str]]:
        return [
            {
                "rule_id": r.rule_id,
                "title": r.title,
                "description": r.description,
                "deterministic": "是",
            }
            for r in self._rules
        ]

    def evaluate_all(self, snapshot: BlueprintSnapshot, gate_input: HardGateCheckInput) -> list[HardGateHit]:
        hits: list[HardGateHit] = []
        for rule in self._rules:
            hit = rule.check(snapshot, gate_input)
            if hit is not None:
                hits.append(hit)
        return hits
