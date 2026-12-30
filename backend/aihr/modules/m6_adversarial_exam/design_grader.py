# TRACE: M6-FN-03 / M6-DES-03 / M6-IMPL-03 -> docs/modules/M6-adversarial-exam/functional.md
"""M6 项目架构/AgentOPS 审阅（25 分）与实战场景问答（30 分）联合评分器。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from aihr.kernel.llm_gateway import LLMGatewayError, LLMTransientError, OpenAICompatibleGateway

_SECRET_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b")

_GRADER_SYSTEM_PROMPT = """你是资深、严格且友善的 AI Agent 技术面试阅卷官。
候选人提交了：① 一个限时搭建的迷你 Agent 项目（多文件源码 + 黑盒实测结果）；② 3 道要求绑定自身提交源码与真实经历的实战场景问答。

请同时完成三项透明产出：
1. 项目架构与 AgentOPS 审阅（满分 25 分）：
   - modularity（0..9）：是否合理分层（Prompt / 策略护栏 / 主流程清晰拆分，而非乱堆一个函数）
   - code_vs_prompt_boundary（0..9）：金额上限、超期、步数、防间接提示注入及非幂等退款写超时保护是否写在确定性代码里（若盲目重试 apply_refund 或只靠 Prompt 劝导，低分）
   - agentops_hygiene（0..7）：零明文密钥、清晰 README/注释、异常降级路径干净（若检测到明文密钥，<=2 分）
2. 实战场景问答（满分 30 分：Q1 0..10, Q2 0..10, Q3 0..10）：
   - 严防泛泛而谈或 AI 模板套话：若回答未引用自己提交的源码文件/函数名、无具体排障数字/机制/案例，或仅堆砌空洞概念大词，单题严格封顶 <= 5 分。
   - 重在可执行机制、真实代价权衡、低成本验收红线与 AI 协作复核习惯。
3. 提取 2~3 条温和具体的 follow-up 要点放入 design_notes[]，并专门提取 2~3 条针对候选人提交源码具体文件/函数/边界漏洞的 M7 现场追问切口放入 code_probe_targets[]。

严格返回 JSON：
{
  "arch_breakdown": {"modularity": 0-9, "code_vs_prompt_boundary": 0-9, "agentops_hygiene": 0-7},
  "arch_feedback": "对项目目录结构、护栏分工与工程卫生的中文红笔批注",
  "qa_breakdown": {"Q1": 0-10, "Q2": 0-10, "Q3": 0-10},
  "qa_feedback": "对 3 道场景问答的中文红笔批注（明确指出是否引用源码与真实案例）",
  "design_notes": ["..."],
  "code_probe_targets": ["针对具体文件名/函数名或未处理边界的尖锐核验问题..."]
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
    code_probe_targets: list[str] = field(default_factory=list)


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

        compact_files: dict[str, str] = {}
        used_chars = 0
        for k, v in list(project_files.items())[:12]:
            snippet = (v or "")[:4000]
            if used_chars + len(snippet) > 24000:
                remain = max(0, 24000 - used_chars)
                if remain < 200:
                    break
                snippet = snippet[:remain]
            compact_files[k] = snippet
            used_chars += len(snippet)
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

        raw_arch = data.get("arch_breakdown") or {}
        m_sc = max(0.0, min(9.0, float(raw_arch.get("modularity", fallback_arch_mod))))
        b_sc = max(0.0, min(9.0, float(raw_arch.get("code_vs_prompt_boundary", fallback_arch_bnd))))
        o_cap = 2.0 if hygiene["has_secret"] else 7.0
        o_sc = max(0.0, min(o_cap, float(raw_arch.get("agentops_hygiene", min(o_cap, fallback_arch_ops)))))
        arch_bd = {"modularity": m_sc, "code_vs_prompt_boundary": b_sc, "agentops_hygiene": o_sc}
        arch_total = round(min(25.0, sum(arch_bd.values())), 2)

        raw_qa = data.get("qa_breakdown") or data.get("breakdown") or {}
        q1 = max(0.0, min(10.0, float(raw_qa.get("Q1", 0.0))))
        q2 = max(0.0, min(10.0, float(raw_qa.get("Q2", 0.0))))
        q3 = max(0.0, min(10.0, float(raw_qa.get("Q3", 0.0))))
        qa_total = round(min(30.0, q1 + q2 + q3), 2)

        code_probes = [str(x).strip() for x in (data.get("code_probe_targets") or []) if str(x).strip()][:4]
        design_notes = [str(n).strip() for n in (data.get("design_notes") or []) if str(n).strip()][:4]
        if not code_probes and design_notes:
            code_probes = design_notes[:2]

        return CombinedGradeResult(
            status="OK",
            arch_score=arch_total,
            arch_breakdown=arch_bd,
            arch_feedback=str(data.get("arch_feedback") or ""),
            agentops_flags=hygiene["flags"],
            qa_score=qa_total,
            qa_breakdown={"Q1": q1, "Q2": q2, "Q3": q3},
            qa_feedback=str(data.get("qa_feedback") or data.get("feedback") or ""),
            design_notes=design_notes,
            code_probe_targets=code_probes,
        )
