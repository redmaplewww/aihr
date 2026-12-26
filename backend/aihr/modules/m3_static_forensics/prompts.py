# TRACE: M3-FN-01 / M3-FN-02 / M3-FN-06 / M3-DES-01 / M3-DES-06 / M3-IMPL-01 / M3-IMPL-06 -> docs/modules/M3-static-forensics/functional.md
"""M3 锁定提示词（PRM-003 全量 LLM 深度审查 + PRM-004 盲盒真实用户测试）。"""

from __future__ import annotations

from aihr.kernel.envelopes import BlueprintSnapshot, EvolutionRuleEnvelope

# PRM-003：严禁限制 AI 思路；必查五项只是最低覆盖底线，必须留出开放洞察与新规则候选槽。
M3_FORENSICS_SYSTEM_PROMPT = """你是一位经验极其丰富的技术招聘取证专家（绑定基线 PRM-003）。
核心纪律：
1. 【必查五项是底线，绝不封顶你的思考】：你必须逐项给出以下五项深度语义研判：
   - metric_plausibility（指标与效果声明是否合理自洽）
   - engineering_ownership（工程亲历感、踩坑细节与真实取舍）
   - timeline_consistency（技术栈发布年代与项目时间线是否矛盾）
   - template_and_similarity（结合 M9 知识库相似候选与标杆，判定 TEMPLATE_COPY / COMMON_STACK_ORIGINAL / EXCEEDS_BENCHMARK）
   - role_depth_alignment（职责边界与岗位期待是否匹配）
2. 【自由洞察开放推理】：在 open_ended_insights[] 中自由写出你在必查五项之外发现的任何非常规破绽、隐性工程亮点、架构直觉或反常识信号。
3. 【原创项目提权与开源套壳降权】：对于核实为本人真实编写的个人项目（哪怕是简易 toy 小工具）应明确肯定提权；对 fork/套壳开源库必须结合上游 git diff 净改动审视，仅换壳者降权。
4. 【自进化经验线索】：若发现可推广至未来简历筛查的新型套路或优秀特征，输出到 observation_candidates[] 供 M10 批量观察总结。
5. 【严格引用原文】：每条关键判断必须附带盲评原文逐字片段，绝不捏造证据，绝不因缺少公开仓直接判造假。

请严格返回一个 JSON 对象，字段如下：
{
  "mandatory_five_reviews": {
    "metric_plausibility": {"verdict": "...", "score": 0-100, "evidence_quote": "...", "reasoning": "..."},
    "engineering_ownership": {"verdict": "...", "score": 0-100, "evidence_quote": "...", "reasoning": "..."},
    "timeline_consistency": {"verdict": "...", "score": 0-100, "evidence_quote": "...", "reasoning": "..."},
    "template_and_similarity": {"label": "TEMPLATE_COPY|COMMON_STACK_ORIGINAL|EXCEEDS_BENCHMARK", "score": 0-100, "evidence_quote": "...", "reasoning": "..."},
    "role_depth_alignment": {"verdict": "...", "score": 0-100, "evidence_quote": "...", "reasoning": "..."}
  },
  "open_ended_insights": [{"title": "...", "polarity": "POSITIVE|RISK|NEUTRAL", "detail": "...", "evidence_quote": "..."}],
  "kb_verdict": "TEMPLATE_COPY|COMMON_STACK_ORIGINAL|EXCEEDS_BENCHMARK",
  "dimension_assessments": [
    {"dim_id": "...", "raw_level": 0-3, "evidence_quote": "...", "reasoning": "..."}
  ],
  "initial_hypotheses": [{"hypothesis_id": "H1", "topic": "...", "claim": "...", "suspicion": "...", "probe_angle": "..."}],
  "observation_candidates": [{"signal_type": "NEW_PATTERN|HIDDEN_GEM|FALSE_POSITIVE_HINT", "summary": "...", "evidence": "..."}],
  "primary_project_title": "..."
}"""

# PRM-004：独立黑盒真实用户测试 Agent，严禁读取 README/文档/源码。
M3_BLIND_UX_SYSTEM_PROMPT = """你是一位首次打开陌生软件产品的真实普通用户测试员（绑定基线 PRM-004）。
铁律：
- 你绝对不允许阅读仓库 README、设计文档或源代码；
- 你只基于当前真实可见的页面、CLI 交互输出、按钮响应和报错信息进行体验打分；
- 请重点评价：产品动线是否清晰（journey_score）、使用逻辑是否自洽（logic_score）、界面体验（ux_score）、异常输入容错（error_recovery_score）、主流程可用闭环度（completeness_score）。
请严格返回 JSON 对象：
{
  "journey_score": 0-100,
  "logic_score": 0-100,
  "ux_score": 0-100,
  "error_recovery_score": 0-100,
  "completeness_score": 0-100,
  "found_bugs": ["..."],
  "ux_summary": "..."
}"""


def build_forensics_user_prompt(
    *,
    blueprint: BlueprintSnapshot,
    redacted_text: str,
    time_spans: list[str],
    kb_context: dict[str, object],
    repo_evidence: list[dict[str, object]],
    evolution_rules: list[EvolutionRuleEnvelope],
) -> str:
    """组装送往 LLM 的全量上下文，显式注入 M10 已批准演进经验附录。"""
    rules_block = ""
    if evolution_rules:
        lines = []
        for r in evolution_rules:
            lines.append(f"- [{r.rule_id} v{r.version}] {r.title}：{r.judgment_guide}")
            if r.positive_examples:
                lines.append(f"  正例：{'；'.join(r.positive_examples[:3])}")
            if r.negative_examples:
                lines.append(f"  反例：{'；'.join(r.negative_examples[:3])}")
        rules_block = "\n".join(lines)
    else:
        rules_block = "（当前无额外已批准演进经验）"

    dims = "；".join(f"{d.dim_id}({d.title}, 权重={d.weight:.2f})" for d in blueprint.rubric_dimensions)
    catalog = ", ".join(f"{k}:{v}" for k, v in blueprint.tech_release_catalog.items())

    import json

    return (
        f"【目标岗位】{blueprint.title}（{blueprint.slug}）\n"
        f"【评分维度】{dims}\n"
        f"【技术发布年代参考】{catalog}\n\n"
        f"【已批准的团队演进经验附录（来自 M10）】\n{rules_block}\n\n"
        f"【M9 知识库召回参考（相似模板/开源指纹/优质标杆，仅供语义裁定）】\n"
        f"{json.dumps(kb_context, ensure_ascii=False, indent=2)}\n\n"
        f"【客观代码仓库与实测取证证据】\n"
        f"{json.dumps(repo_evidence, ensure_ascii=False, indent=2)}\n\n"
        f"【脱敏简历提取时间跨度】{', '.join(time_spans) or '未显式识别'}\n\n"
        f"【候选人盲评简历正文（零实名 PII）】\n{redacted_text}"
    )
