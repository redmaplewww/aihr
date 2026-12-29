# TRACE: M6-FN-03 / M6-DES-03 / M6-IMPL-03 -> docs/modules/M6-adversarial-exam/functional.md
"""M6 项目架构/AgentOPS 审阅（25 分）与实战场景问答（30 分）联合评分器。"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from typing import Any

from aihr.kernel.llm_gateway import LLMGatewayError, LLMTransientError, OpenAICompatibleGateway

_SECRET_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b")
_PRIORITY_FILES: tuple[str, ...] = ("agent_app.py", "guardrails.py", "prompts.py", "README.md")


def _safe_bounded_float(value: Any, default: float, lo: float, hi: float) -> float:
    if value is None or isinstance(value, bool):
        return max(lo, min(hi, default))
    try:
        num = float(value)
    except (TypeError, ValueError):
        return max(lo, min(hi, default))
    if not math.isfinite(num):
        return max(lo, min(hi, default))
    return max(lo, min(hi, num))


def _prioritize_project_files(project_files: dict[str, str], limit: int = 8) -> dict[str, str]:
    order_map = {name.lower(): idx for idx, name in enumerate(_PRIORITY_FILES)}
    keys = sorted(
        project_files.keys(),
        key=lambda k: (order_map.get(k.lower(), len(_PRIORITY_FILES)), k),
    )
    return {k: str(project_files.get(k) or "")[:2200] for k in keys[:limit]}

_GRADER_SYSTEM_PROMPT = """你是资深、友好的 AI Agent 技术面试阅卷官。
候选人提交了：① 一个限时搭建的迷你 Agent 项目（多文件源码 + 黑盒实测结果）；② 3 道结合自身经历的实战场景问答。

请同时完成两项透明评分：
1. 项目架构与 AgentOPS 审阅（满分 25 分）：
   - modularity（0..9）：是否合理分层（Prompt / 策略护栏 / 主流程清晰拆分，而非乱堆一个函数）
   - code_vs_prompt_boundary（0..9）：金额上限、超期、步数等硬底线是否写在确定性代码里（若只靠 Prompt 劝导或盲信用户口头“特批”，低分）
   - agentops_hygiene（0..7）：零明文密钥、清晰 README/注释、异常降级路径干净（若检测到明文密钥，<=2 分）
2. 实战场景问答（满分 30 分：Q1 0..10, Q2 0..10, Q3 0..10）：
   - 重在可执行机制、真实代价权衡与低成本验收红线，严禁为八股大词给高分。
3. 提取 2~3 条温和具体的 follow-up 要点放入 design_notes[] 供后续 M7 面试官自然展开深聊。

严格返回 JSON：
{
  "arch_breakdown": {"modularity": 0-9, "code_vs_prompt_boundary": 0-9, "agentops_hygiene": 0-7},
  "arch_feedback": "对项目目录结构、护栏分工与工程卫生的中文红笔批注",
  "qa_breakdown": {"Q1": 0-10, "Q2": 0-10, "Q3": 0-10},
  "qa_feedback": "对 3 道场景问答的中文红笔批注",
  "design_notes": ["..."]
}"""


def run_static_agentops_hygiene(project_files: dict[str, str]) -> dict[str, Any]:
    flags: list[str] = []
    has_secret = False
    for name, content in project_files.items():
        if _SECRET_RE.search(content or ""):
            has_secret = True
            flags.append(f"检测到疑似明文密钥硬编码：{name}")
    py_files = [n for n in project_files if n.endswith(".py") and n != "mock_tools.py"]
    has_doc = any(n.lower().endswith(".md") for n in project_files)
    if len(py_files) >= 3:
        flags.append(f"模块化良好（共 {len(py_files)} 个 Python 源码文件）")
    elif len(py_files) == 1:
        flags.append("单文件实现，职责尚未拆分")
    if has_doc:
        flags.append("包含 Markdown 说明文档")
    return {
        "has_secret": has_secret,
        "py_file_count": len(py_files),
        "has_doc": has_doc,
        "flags": flags,
    }


@dataclass
class CombinedGradeResult:
    status: str  # OK | PENDING_LLM
    arch_score: float
    arch_breakdown: dict[str, float]
    arch_feedback: str
    agentops_flags: list[str]
    qa_score: float
    qa_breakdown: dict[str, float]
    qa_feedback: str
    design_notes: list[str]


class ShortDesignGrader:
    def __init__(self, gateway: OpenAICompatibleGateway | None) -> None:
        self.gateway = gateway

    def grade_project_and_qa(
        self,
        *,
        project_files: dict[str, str],
        blackbox_result: dict[str, Any],
        questions: list[dict[str, Any]],
        answers: dict[str, str],
    ) -> CombinedGradeResult:
        hygiene = run_static_agentops_hygiene(project_files)
        non_empty = {k: (v or "").strip() for k, v in (answers or {}).items() if (v or "").strip()}

        # 离线静态兜底估算（未配置 LLM 时诚实标 PENDING_LLM，不乱给假高分）
        fallback_arch_mod = min(9.0, 3.0 + hygiene["py_file_count"] * 2.0)
        fallback_arch_bnd = 6.0 if float(blackbox_result.get("score", 0.0)) >= 35.0 else 3.0
        fallback_arch_ops = 2.0 if hygiene["has_secret"] else (6.0 if hygiene["has_doc"] else 4.0)
        fallback_arch_bd = {
            "modularity": fallback_arch_mod,
            "code_vs_prompt_boundary": fallback_arch_bnd,
            "agentops_hygiene": fallback_arch_ops,
        }

        if self.gateway is None or not self.gateway.is_configured:
            notes = [f"{k}：{v[:80]}" for k, v in list(non_empty.items())[:3]]
            return CombinedGradeResult(
                status="PENDING_LLM",
                arch_score=round(sum(fallback_arch_bd.values()), 2),
                arch_breakdown=fallback_arch_bd,
                arch_feedback="大模型阅卷未配置，以上为静态 AgentOPS 预检参考分。",
                agentops_flags=hygiene["flags"],
                qa_score=0.0,
                qa_breakdown={"Q1": 0.0, "Q2": 0.0, "Q3": 0.0},
                qa_feedback="大模型阅卷密钥尚未配置，已保留原始回答与项目文件待复核。",
                design_notes=notes,
            )

        compact_files = _prioritize_project_files(project_files, limit=8)
        compact_cases = [
            {
                "case_id": c.get("case_id"),
                "title": c.get("title"),
                "passed": c.get("passed"),
                "decision": c.get("decision"),
                "error": c.get("error", ""),
            }
            for c in (blackbox_result.get("cases") or [])
        ]
        user_payload = json.dumps(
            {
                "static_agentops_hygiene": hygiene,
                "project_files": compact_files,
                "blackbox_cases": compact_cases,
                "questions": questions,
                "answers": non_empty,
            },
            ensure_ascii=False,
            indent=2,
        )
        try:
            data = self.gateway.chat_json(_GRADER_SYSTEM_PROMPT, user_payload, temperature=0.1)
        except (LLMTransientError, LLMGatewayError) as exc:
            notes = [f"{k}：{v[:80]}" for k, v in list(non_empty.items())[:3]]
            return CombinedGradeResult(
                status="PENDING_LLM",
                arch_score=round(sum(fallback_arch_bd.values()), 2),
                arch_breakdown=fallback_arch_bd,
                arch_feedback=f"模型阅卷暂不可用，保留静态预检分：{exc}",
                agentops_flags=hygiene["flags"],
                qa_score=0.0,
                qa_breakdown={"Q1": 0.0, "Q2": 0.0, "Q3": 0.0},
                qa_feedback=f"模型阅卷暂不可用，已停驻待重试：{exc}",
                design_notes=notes,
            )

        parsed = data if isinstance(data, dict) else {}
        raw_arch = parsed.get("arch_breakdown")
        raw_arch = raw_arch if isinstance(raw_arch, dict) else {}
        m_sc = _safe_bounded_float(raw_arch.get("modularity"), fallback_arch_mod, 0.0, 9.0)
        b_sc = _safe_bounded_float(raw_arch.get("code_vs_prompt_boundary"), fallback_arch_bnd, 0.0, 9.0)
        o_cap = 2.0 if hygiene["has_secret"] else 7.0
        o_sc = _safe_bounded_float(raw_arch.get("agentops_hygiene"), min(o_cap, fallback_arch_ops), 0.0, o_cap)
        arch_bd = {"modularity": m_sc, "code_vs_prompt_boundary": b_sc, "agentops_hygiene": o_sc}
        arch_total = round(min(25.0, sum(arch_bd.values())), 2)

        raw_qa_cand = parsed.get("qa_breakdown")
        if not isinstance(raw_qa_cand, dict):
            raw_qa_cand = parsed.get("breakdown")
        raw_qa = raw_qa_cand if isinstance(raw_qa_cand, dict) else {}
        q1 = _safe_bounded_float(raw_qa.get("Q1"), 0.0, 0.0, 10.0)
        q2 = _safe_bounded_float(raw_qa.get("Q2"), 0.0, 0.0, 10.0)
        q3 = _safe_bounded_float(raw_qa.get("Q3"), 0.0, 0.0, 10.0)
        qa_total = round(min(30.0, q1 + q2 + q3), 2)

        raw_notes = parsed.get("design_notes")
        notes = [str(n) for n in raw_notes if n is not None][:4] if isinstance(raw_notes, list) else []

        return CombinedGradeResult(
            status="OK",
            arch_score=arch_total,
            arch_breakdown=arch_bd,
            arch_feedback=str(parsed.get("arch_feedback") or ""),
            agentops_flags=hygiene["flags"],
            qa_score=qa_total,
            qa_breakdown={"Q1": q1, "Q2": q2, "Q3": q3},
            qa_feedback=str(parsed.get("qa_feedback") or parsed.get("feedback") or ""),
            design_notes=notes,
        )
