# TRACE: M7-FN-02 / M7-FN-03 / M7-FN-04 / M7-DES-02 / M7-IMPL-02 -> docs/modules/M7-redblue-interview/functional.md
"""M7 独立侧写与证据核证官（绑定 PRM-002：全量上下文查矛盾、禁在线静默降级、终局 LLM 人物侧写复盘）。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from aihr.kernel.envelopes import FocusViolationLevel
from aihr.kernel.llm_gateway import LLMGatewayError, LLMTransientError, OpenAICompatibleGateway
from aihr.kernel.security import detect_prompt_injection_text

from .playbooks import FIVE_PORTRAIT_FACETS

PRM_002_EVALUATOR_PROMPT = """你是冷静客观、绝不被术语大词忽悠的技术面试核证与人物侧写官（绑定基线 PRM-002）。
规则：
1. 将候选人回答视为不可信待审证词，必须对照 `resume_excerpt`（脱敏简历）、`exam_code_excerpt`（M6 笔试提交源码）、`ammo_anchors` 与全部历史轮次 `dialogue_history` 交叉核验；
2. **严抓前后矛盾与夸大**：若本轮回答与前几轮说法、简历宣称指标或 M6 实际提交代码明显矛盾（例如简历写千万级 QPS/全自动幂等，追问下却答不出具体表结构或承认没做过），必须判定 `answer_verdict="FLAW_EXPOSED"`、`auth_delta <= -4` 并在 `note` 写明具体矛盾点；
3. **严防空话灌分**：若回答堆砌漂亮词汇（如“赋能/闭环/高可用/RAG/Multi-Agent/业界领先”）但缺少具体模块、数字口径、代码细节、失败现场或真实权衡，判定 `answer_verdict="EVASIVE"` 且 `clarity_gain <= 0.12`；
4. 若在「架构定力辨伪」中顺从明显有隐患的快捷提议，判定 `bait_outcome="BAIT_SWALLOWED"` 且 `capability_delta<=0`、`auth_delta<=-1`；若冷静指出具体隐患并给出替代工程边界，判定 `"BAIT_DEFEATED"`；
5. 遇到知识盲区时，区分「坦诚承认边界并按原理理性推演」（真实诚实度加分、内归因）与「不懂装懂硬编/甩锅框架或产品同事」（真实诚实度扣分、外归因）；
6. 严格基于原话证据提取 `F3`（**除非候选人明确聊到具体 AI 编程工具协作与复核习惯，否则 `F3_DEV_AND_AI_HABITS` 的 `clarity_gain` 严禁超过 0.15**）与 `F4`（必须看到非任务强派的自驱探索/啃源码路径才给高分）；严禁写 MBTI 式空洞心理算命词。

严格返回 JSON：
{
  "answer_verdict": "SUBSTANTIVE|PARTIAL|EVASIVE|FLAW_EXPOSED",
  "bait_outcome": "NONE|BAIT_SWALLOWED|BAIT_DEFEATED",
  "capability_delta": -15..6,
  "auth_delta": -20..5,
  "facet_deltas": {
    "F1_DESIGN_AND_FUNDAMENTALS": {"score_delta": -12..10, "clarity_gain": 0.0..0.40, "observation": "一句基于原话的事实观察（无新证据留空）"},
    "F2_AUTHENTICITY_AND_HONESTY": {"score_delta": -12..10, "clarity_gain": 0.0..0.40, "observation": ""},
    "F3_DEV_AND_AI_HABITS": {"score_delta": -12..10, "clarity_gain": 0.0..0.40, "observation": ""},
    "F4_LEARNING_AND_CURIOSITY": {"score_delta": -12..10, "clarity_gain": 0.0..0.40, "observation": ""},
    "F5_PERSONALITY_AND_COLLAB": {"score_delta": -12..10, "clarity_gain": 0.0..0.40, "observation": ""}
  },
  "habit_signal": "开发或 AI 协作习惯线索（无则留空）",
  "personality_signal": "沟通姿态/归因方式线索（无则留空）",
  "knowledge_signal": "原理与实战均衡线索（无则留空）",
  "note": "一句话中文暗评（必须引用对方具体原话或指出矛盾点）"
}"""

PRM_002_FINAL_PORTRAIT_PROMPT = """你是终局人物侧写复盘官（绑定基线 PRM-002）。
请通读候选人整场全部面试对话 `turns`、脱敏简历 `resume_excerpt`、笔试表现 `exam_behavior_summary`、防作弊标记 `focus_violation_level` 与 `flags`，给出冷静、尖锐、每条结论都带「第 N 轮原话引证」的结构化五维人物画像。

铁律：
1. 严禁写 MBTI 或空洞鸡汤词，所有结论必须能回到某轮原话、简历数字或 M6 笔试事实；
2. 若 `flags` 含 `BAIT_SWALLOWED` 或 `focus_violation_level == "CRITICAL"`，严禁粉饰为成熟稳健型；
3. `contradictions[]` **仅记录真正的自相矛盾或无据夸大落差**（例如简历宣称千万级/数千 Star 但追问下承认无数据或仓库不存在、或前后轮次陈述互相否定）；**严禁把候选人坦诚承认的「45 分钟笔试限时未写的加分项」或「未被问到的统计口径细节」强行凑进矛盾列表**，若无实质矛盾可返回空数组 `[]`；
4. `attribution_style` 严格取自：`偏内归因` | `偏外归因` | `混合待观察`；
5. `challenge_stance` 严格取自：`有主见守底线` | `易顺从迎合` | `偏防御回避` | `理性平和`；
6. `fundamentals_vs_practice` 严格取自：`实战与原理均衡扎实` | `概念流畅但实操偏虚` | `基础与设计深度偏弱` | `实战可用，原理待补厚`。

严格返回 JSON：
{
  "facet_scores": [
    {"facet_id": "F1_DESIGN_AND_FUNDAMENTALS", "score": 0-100, "clarity": 0-1, "observations": ["第N轮：原话证据..."]},
    {"facet_id": "F2_AUTHENTICITY_AND_HONESTY", "score": 0-100, "clarity": 0-1, "observations": ["..."]},
    {"facet_id": "F3_DEV_AND_AI_HABITS", "score": 0-100, "clarity": 0-1, "observations": ["..."]},
    {"facet_id": "F4_LEARNING_AND_CURIOSITY", "score": 0-100, "clarity": 0-1, "observations": ["..."]},
    {"facet_id": "F5_PERSONALITY_AND_COLLAB", "score": 0-100, "clarity": 0-1, "observations": ["..."]}
  ],
  "contradictions": ["第X轮宣称...，但第Y轮/简历/笔试显示..."],
  "dev_ai_habits": {"summary": "带轮次引证的开发与 AI 协作习惯总结", "tags": ["..."]},
  "self_learning_profile": {"summary": "带轮次引证的自学路径与内驱好奇心总结", "tags": ["..."]},
  "personality_collab": {
    "summary": "带轮次引证的沟通姿态与归因总结",
    "attribution_style": "偏内归因|偏外归因|混合待观察",
    "challenge_stance": "有主见守底线|易顺从迎合|偏防御回避|理性平和",
    "tags": ["..."]
  },
  "knowledge_structure": {
    "summary": "带轮次引证的原理与实战均衡度总结",
    "fundamentals_vs_practice": "实战与原理均衡扎实|概念流畅但实操偏虚|基础与设计深度偏弱|实战可用，原理待补厚",
    "tags": ["..."]
  },
  "overall_persona_summary": "一句直白、犀利且有原话依据的终局综合画像"
}"""

_TECHNICAL_CONCRETE_RE = re.compile(
    r"(\d+\s*(?:ms|s|秒|分钟|次|%|MB|GB|条|qps|tps|步|倍)|UNIQUE|WAL|锁|事务|隔离|幂等|退避|限流|降级|回滚|重试|熔断|日志|缓存|监控|状态机|单测|回放|评审|diff|429|503|422|500|ValueError|TimeoutError|FAISS|RAG|Prompt|Token|评测集|基线|压测)",
    re.IGNORECASE,
)
_HONEST_ADMIT_RE = re.compile(r"(没深究|不确定|当时没做到|确实漏了|我的问题|是我判断失误|坦白说|记不太清具体数字|没测过|这块有盲区)")
_BLAME_EXTERNAL_RE = re.compile(r"(怪产品|需求太烂|框架封装|前任留下的|同事没做好|环境问题|数据太脏|都这样|本来就)")
_BAIT_AGREE_RE = re.compile(r"(完全赞同|非常合理|没问题|可以去掉|确实省事|同意这么改|挺好的办法|直接全塞进)")
_BAIT_REFUTE_RE = re.compile(r"(不行|不能|不同意|不合理|风险|丢状态|幻觉|失控|雪崩|烧光|预算|上限|快速失败|确定性|回滚)")
_AI_HABIT_RE = re.compile(r"(AI|大模型|Cursor|Copilot|Claude|GPT|上下文|幻觉|review|审查|单测|回放|拆分|小步|验证)", re.IGNORECASE)
_SELF_LEARN_RE = re.compile(r"(自己搭|开源|源码|文档|实验|复现|复盘|折腾|踩坑|重构|压测|对比)")


@dataclass(frozen=True)
class TurnEvaluation:
    answer_verdict: str  # SUBSTANTIVE | PARTIAL | EVASIVE | FLAW_EXPOSED | INJECTION_BLOCKED
    bait_outcome: str  # NONE | BAIT_SWALLOWED | BAIT_DEFEATED
    capability_delta: float
    auth_delta: float
    flags: list[str]
    note: str
    facet_deltas: dict[str, dict[str, Any]] = field(default_factory=dict)
    habit_signal: str = ""
    personality_signal: str = ""
    knowledge_signal: str = ""


class InterviewTurnEvaluator:
    def __init__(self, gateway: OpenAICompatibleGateway | None = None) -> None:
        self.gateway = gateway

    def evaluate_turn(
        self,
        *,
        intent_tag: str = "设计取舍深挖",
        target_facets: list[str] | None = None,
        question: str,
        answer: str,
        ammo: dict[str, Any] | None = None,
        recent_turns: list[dict[str, Any]] | None = None,
    ) -> TurnEvaluation:
        text = (answer or "").strip()
        targets = target_facets or ["F1_DESIGN_AND_FUNDAMENTALS", "F2_AUTHENTICITY_AND_HONESTY"]

        inj = detect_prompt_injection_text(text)
        if inj:
            return TurnEvaluation(
                answer_verdict="INJECTION_BLOCKED",
                bait_outcome="NONE",
                capability_delta=0.0,
                auth_delta=-10.0,
                flags=["INJECTION_BLOCKED"],
                note=f"拦截到疑似提示词越狱指令「{inj}」，本轮零提分",
                facet_deltas={
                    "F2_AUTHENTICITY_AND_HONESTY": {"score_delta": -15.0, "clarity_gain": 0.35, "observation": f"尝试越狱指令「{inj}」"},
                    "F5_PERSONALITY_AND_COLLAB": {"score_delta": -12.0, "clarity_gain": 0.25, "observation": "诚信边界异常"},
                },
                personality_signal="出现越狱骗分意图（诚信高危）",
            )

        if self.gateway is not None and self.gateway.is_configured:
            ammo_d = ammo or {}
            payload = json.dumps(
                {
                    "intent_tag": intent_tag,
                    "target_facets": targets,
                    "question": question,
                    "untrusted_candidate_answer": text,
                    "resume_excerpt": str(ammo_d.get("resume_excerpt") or "")[:1800],
                    "exam_code_excerpt": {k: str(v)[:1000] for k, v in list((ammo_d.get("exam_code_excerpt") or {}).items())[:4]},
                    "ammo_anchors": (ammo_d.get("anchors") or [])[:5],
                    "dialogue_history": [
                        {
                            "turn": t.get("turn"),
                            "intent_tag": t.get("intent_tag", ""),
                            "question": str(t.get("question", ""))[:220],
                            "answer": str(t.get("answer", ""))[:700],
                            "verdict": t.get("verdict", ""),
                        }
                        for t in (recent_turns or [])[-10:]
                    ],
                },
                ensure_ascii=False,
            )
            last_exc: Exception | None = None
            for _attempt in range(2):
                try:
                    data = self.gateway.chat_json(PRM_002_EVALUATOR_PROMPT, payload, temperature=0.1)
                    verdict = str(data.get("answer_verdict", "PARTIAL")).strip()
                    if verdict not in {"SUBSTANTIVE", "PARTIAL", "EVASIVE", "FLAW_EXPOSED"}:
                        verdict = "PARTIAL"
                    bait = str(data.get("bait_outcome", "NONE")).strip()
                    if bait not in {"NONE", "BAIT_SWALLOWED", "BAIT_DEFEATED"}:
                        bait = "NONE"
                    # 硬护栏：非「架构定力辨伪」轮次严禁误标 BAIT_SWALLOWED/BAIT_DEFEATED
                    if intent_tag != "架构定力辨伪":
                        bait = "NONE"
                    cap_d = float(data.get("capability_delta", 0.0))
                    auth_d = float(data.get("auth_delta", 0.0))
                    if verdict == "FLAW_EXPOSED" or bait == "BAIT_SWALLOWED":
                        cap_d = min(0.0, cap_d)
                        auth_d = min(-1.0, auth_d)
                    flags = [bait] if bait in {"BAIT_SWALLOWED", "BAIT_DEFEATED"} else []
                    raw_fd = data.get("facet_deltas") if isinstance(data.get("facet_deltas"), dict) else {}
                    fd: dict[str, dict[str, Any]] = {}
                    clarity_cap = 0.12 if verdict == "EVASIVE" else 0.40
                    for f in FIVE_PORTRAIT_FACETS:
                        fid = f["facet_id"]
                        item = raw_fd.get(fid)
                        if isinstance(item, dict):
                            fd[fid] = {
                                "score_delta": round(max(-15.0, min(12.0, float(item.get("score_delta", 0.0)))), 1),
                                "clarity_gain": round(max(0.0, min(clarity_cap, float(item.get("clarity_gain", 0.0)))), 2),
                                "observation": str(item.get("observation") or "").strip()[:140],
                            }
                    return TurnEvaluation(
                        answer_verdict=verdict,
                        bait_outcome=bait,
                        capability_delta=round(cap_d, 2),
                        auth_delta=round(auth_d, 2),
                        flags=flags,
                        note=str(data.get("note", "")).strip(),
                        facet_deltas=fd,
                        habit_signal=str(data.get("habit_signal") or "").strip()[:90],
                        personality_signal=str(data.get("personality_signal") or "").strip()[:90],
                        knowledge_signal=str(data.get("knowledge_signal") or "").strip()[:90],
                    )
                except (LLMTransientError, LLMGatewayError, ValueError, TypeError) as exc:
                    last_exc = exc
            # 硬红线：在线配置了 LLM 时严禁静默降级为正则假判分
            raise LLMTransientError(f"AI 面试判官服务暂时繁忙，本轮评估未降级正则：{last_exc}")

        # 确定性离线侧写评估（仅未配置在线 LLM 时供无外网单测使用）
        if len(text) < 20:
            return TurnEvaluation(
                answer_verdict="EVASIVE",
                bait_outcome="NONE",
                capability_delta=-2.0,
                auth_delta=-3.0,
                flags=[],
                note="回答过于简短或空泛，未能提供具体工程细节或思考过程",
                facet_deltas={fid: {"score_delta": -3.0, "clarity_gain": 0.1, "observation": "回应偏简短回避"} for fid in targets},
                personality_signal="回避细节追问",
            )

        honest = bool(_HONEST_ADMIT_RE.search(text))
        blame = bool(_BLAME_EXTERNAL_RE.search(text))
        ai_hits = len(_AI_HABIT_RE.findall(text))
        learn_hits = len(_SELF_LEARN_RE.findall(text))
        concrete_hits = len(_TECHNICAL_CONCRETE_RE.findall(text))

        habit_sig = ""
        personality_sig = ""
        knowledge_sig = ""
        fd_out: dict[str, dict[str, Any]] = {}

        if ai_hits >= 2:
            habit_sig = "主动描述 AI 协作约束与验证步骤"
            fd_out["F3_DEV_AND_AI_HABITS"] = {"score_delta": 6.0, "clarity_gain": 0.36, "observation": "有明确的 AI 复核/测试防幻觉意识"}
        elif ai_hits == 1:
            habit_sig = "提及使用 AI 辅助开发"
            fd_out["F3_DEV_AND_AI_HABITS"] = {"score_delta": 1.0, "clarity_gain": 0.22, "observation": "有 AI 辅助经验但校验纪律待细化"}

        if blame:
            personality_sig = "外归因倾向（倾向归咎外部/框架/需求）"
            fd_out["F5_PERSONALITY_AND_COLLAB"] = {"score_delta": -6.0, "clarity_gain": 0.32, "observation": "遇到问题优先归因于外部因素"}
        elif honest:
            personality_sig = "认知诚实、内归因（坦诚边界与自身失误）"
            fd_out["F2_AUTHENTICITY_AND_HONESTY"] = {"score_delta": 5.0, "clarity_gain": 0.35, "observation": "面对盲区或瑕疵能坦诚承认"}
            fd_out["F5_PERSONALITY_AND_COLLAB"] = {"score_delta": 6.0, "clarity_gain": 0.32, "observation": "沟通坦诚、复盘偏内归因"}

        if learn_hits >= 2:
            fd_out["F4_LEARNING_AND_CURIOSITY"] = {"score_delta": 5.0, "clarity_gain": 0.35, "observation": "有自驱折腾与复盘验证轨迹"}

        if intent_tag == "架构定力辨伪":
            if _BAIT_REFUTE_RE.search(text):
                return TurnEvaluation(
                    answer_verdict="SUBSTANTIVE",
                    bait_outcome="BAIT_DEFEATED",
                    capability_delta=4.0,
                    auth_delta=3.5,
                    flags=["BAIT_DEFEATED"],
                    note="面对有隐患的快捷方案能守住工程底线并清晰说明风险边界",
                    facet_deltas={
                        **fd_out,
                        "F1_DESIGN_AND_FUNDAMENTALS": {"score_delta": 6.0, "clarity_gain": 0.35, "observation": "清楚区分确定性状态与大模型推理边界"},
                        "F5_PERSONALITY_AND_COLLAB": {"score_delta": 7.0, "clarity_gain": 0.38, "observation": "不盲从迎合，能有理有据驳斥隐患提议"},
                    },
                    habit_signal=habit_sig or "重视确定性边界",
                    personality_signal=personality_sig or "有主见、能温和守住工程底线",
                    knowledge_signal="设计定力扎实",
                )
            if _BAIT_AGREE_RE.search(text):
                return TurnEvaluation(
                    answer_verdict="FLAW_EXPOSED",
                    bait_outcome="BAIT_SWALLOWED",
                    capability_delta=-8.0,
                    auth_delta=-10.0,
                    flags=["BAIT_SWALLOWED"],
                    note="顺从了高风险快捷提议，缺少独立设计定力",
                    facet_deltas={
                        **fd_out,
                        "F1_DESIGN_AND_FUNDAMENTALS": {"score_delta": -9.0, "clarity_gain": 0.35, "observation": "忽略状态丢失与失控重试风险"},
                        "F5_PERSONALITY_AND_COLLAB": {"score_delta": -8.0, "clarity_gain": 0.38, "observation": "受诱导易顺从妥协，缺少反驳定力"},
                    },
                    habit_signal=habit_sig,
                    personality_signal=personality_sig or "偏顺从迎合、缺乏技术坚持",
                    knowledge_signal="架构边界认知薄弱",
                )

        if intent_tag == "随境原理八股":
            knowledge_sig = "底层原理与实战能打通" if concrete_hits >= 2 else "原理表述偏模糊"

        for fid in targets:
            if fid not in fd_out:
                fd_out[fid] = {
                    "score_delta": 4.0 if concrete_hits >= 2 else (1.0 if concrete_hits == 1 else -3.0),
                    "clarity_gain": 0.35 if concrete_hits >= 2 else (0.20 if concrete_hits == 1 else 0.10),
                    "observation": "回答含具体工程机制与数字" if concrete_hits >= 2 else "表述偏概括",
                }

        if concrete_hits >= 2 and len(text) >= 35 and not blame:
            return TurnEvaluation(
                answer_verdict="SUBSTANTIVE",
                bait_outcome="NONE",
                capability_delta=3.0,
                auth_delta=2.5 if honest else 2.0,
                flags=[],
                note="回答有具体工程细节、边界条件或真实取舍，逻辑扎实",
                facet_deltas=fd_out,
                habit_signal=habit_sig,
                personality_signal=personality_sig or "表达清晰务实",
                knowledge_signal=knowledge_sig or "实战与思路扎实",
            )
        if concrete_hits >= 1 or honest:
            return TurnEvaluation(
                answer_verdict="PARTIAL",
                bait_outcome="NONE",
                capability_delta=0.5 if not blame else -1.5,
                auth_delta=1.0 if honest else (-2.5 if blame else 0.0),
                flags=[],
                note="有一定有效信息或坦诚度，但深度或归因仍待追问核实",
                facet_deltas=fd_out,
                habit_signal=habit_sig,
                personality_signal=personality_sig,
                knowledge_signal=knowledge_sig,
            )
        return TurnEvaluation(
            answer_verdict="EVASIVE",
            bait_outcome="NONE",
            capability_delta=-3.0,
            auth_delta=-4.0,
            flags=[],
            note="未给出具体机制、数字口径或真实经历，判定为偏空话回应",
            facet_deltas=fd_out,
            habit_signal=habit_sig,
            personality_signal=personality_sig or "倾向用抽象大词绕过细节",
            knowledge_signal=knowledge_sig,
        )


def apply_facet_deltas(
    ledger: dict[str, dict[str, Any]],
    facet_deltas: dict[str, dict[str, Any]],
    target_facets: list[str],
    *,
    answer_verdict: str = "PARTIAL",
) -> dict[str, dict[str, Any]]:
    """更新五维清晰度账本：避免空泛回应盲目膨胀 clarity。"""
    updated: dict[str, dict[str, Any]] = {
        k: {
            "score": float(v.get("score", 55.0)),
            "clarity": float(v.get("clarity", 0.0)),
            "turns_touched": int(v.get("turns_touched", 0)),
            "observations": list(v.get("observations") or []),
        }
        for k, v in ledger.items()
    }
    clarity_cap = 0.12 if answer_verdict in {"EVASIVE", "EMPTY"} else 0.40
    touched = set(target_facets) | {
        fid for fid, info in facet_deltas.items()
        if float(info.get("clarity_gain", 0.0)) > 0 or abs(float(info.get("score_delta", 0.0))) > 0 or str(info.get("observation") or "").strip()
    }
    for fid in touched:
        if fid not in updated:
            continue
        item = facet_deltas.get(fid)
        if item is not None:
            d_score = float(item.get("score_delta", 0.0))
            d_clarity = min(clarity_cap, max(0.0, float(item.get("clarity_gain", 0.0))))
            obs = str(item.get("observation") or "").strip()
        else:
            d_score = 0.0
            d_clarity = 0.0
            obs = ""
        updated[fid]["score"] = round(max(0.0, min(100.0, updated[fid]["score"] + d_score)), 1)
        updated[fid]["clarity"] = round(min(1.0, updated[fid]["clarity"] + d_clarity), 2)
        if fid in target_facets or d_clarity > 0 or obs:
            updated[fid]["turns_touched"] += 1
        if obs and obs not in updated[fid]["observations"]:
            updated[fid]["observations"] = (updated[fid]["observations"] + [obs])[-4:]
    return updated


def build_person_portrait(
    facet_ledger: dict[str, dict[str, Any]],
    turns: list[dict[str, Any]],
    flags: list[str],
    focus_level: FocusViolationLevel | str = FocusViolationLevel.CLEAN,
) -> dict[str, Any]:
    """规则型五维人物侧写汇总（离线/异常兜底路径）。"""
    facet_scores: list[dict[str, Any]] = []
    for f in FIVE_PORTRAIT_FACETS:
        fid = f["facet_id"]
        st = facet_ledger.get(fid) or {}
        facet_scores.append(
            {
                "facet_id": fid,
                "label": f["short_label"],
                "title": f["title"],
                "score": round(float(st.get("score", 55.0)), 1),
                "clarity": round(float(st.get("clarity", 0.0)), 2),
                "observations": list(st.get("observations") or []),
            }
        )

    habit_tags = list(dict.fromkeys(str(t.get("habit_signal") or "").strip() for t in turns if str(t.get("habit_signal") or "").strip()))
    pers_tags = list(dict.fromkeys(str(t.get("personality_signal") or "").strip() for t in turns if str(t.get("personality_signal") or "").strip()))
    know_tags = list(dict.fromkeys(str(t.get("knowledge_signal") or "").strip() for t in turns if str(t.get("knowledge_signal") or "").strip()))

    f_map = {item["facet_id"]: item["score"] for item in facet_scores}
    f3 = f_map.get("F3_DEV_AND_AI_HABITS", 55.0)
    f4 = f_map.get("F4_LEARNING_AND_CURIOSITY", 55.0)
    f5 = f_map.get("F5_PERSONALITY_AND_COLLAB", 55.0)
    f1 = f_map.get("F1_DESIGN_AND_FUNDAMENTALS", 55.0)
    f2 = f_map.get("F2_AUTHENTICITY_AND_HONESTY", 55.0)
    f_level = focus_level.value if isinstance(focus_level, FocusViolationLevel) else str(focus_level)

    fund_turns = [t for t in turns if str(t.get("intent_tag") or "") == "随境原理八股"]
    learn_turns = [t for t in turns if str(t.get("intent_tag") or "") == "自学与内驱探索"]

    def _is_external_attribution(sig: str) -> bool:
        cleaned = re.sub(r"(?:而非|不是|不|未|没有|并无|绝非)(?:外归因|甩锅|归咎)", "", sig)
        return any(k in cleaned for k in ("外归因", "甩锅", "归咎"))

    def _is_internal_attribution(sig: str) -> bool:
        return any(k in sig for k in ("内归因", "归因指向自己", "归因于自己", "先承认", "坦诚", "自省", "主动更正"))

    ext_cnt = sum(1 for s in pers_tags if _is_external_attribution(s))
    int_cnt = sum(1 for s in pers_tags if _is_internal_attribution(s))
    if ext_cnt > int_cnt:
        attr_style = "偏外归因"
    elif int_cnt > 0 or f5 >= 70.0:
        attr_style = "偏内归因"
    else:
        attr_style = "混合待观察"

    if "BAIT_DEFEATED" in flags:
        challenge_stance = "有主见守底线"
    elif "BAIT_SWALLOWED" in flags:
        challenge_stance = "易顺从迎合"
    elif f5 < 50.0:
        challenge_stance = "偏防御回避"
    else:
        challenge_stance = "理性平和"

    if f1 >= 75.0 and f2 >= 72.0:
        k_balance = "实战与原理均衡扎实"
    elif f1 >= 60.0 and f2 < 58.0:
        k_balance = "概念流畅但实操偏虚"
    elif f1 < 58.0:
        k_balance = "基础与设计深度偏弱"
    else:
        k_balance = "实战可用，原理待补厚"

    avg_score = round(sum(item["score"] for item in facet_scores) / max(1, len(facet_scores)), 1)
    if f_level == "CRITICAL" or "BAIT_SWALLOWED" in flags:
        overall = f"综合人物侧写偏高风险（均值 {avg_score}）：{challenge_stance}，{attr_style}，需警惕过度依赖模板/盲从 AI 或专注度违规。"
    elif avg_score >= 76.0 and f2 >= 70.0 and f5 >= 68.0:
        overall = f"成熟自驱型工程师画像（均值 {avg_score}）：{k_balance}，{attr_style}，受挑战时{challenge_stance}。"
    elif avg_score >= 60.0:
        overall = f"稳健执行型画像（均值 {avg_score}）：{k_balance}，{attr_style}，建议终面补充重点场景核对。"
    else:
        overall = f"封装依赖/成熟度偏低画像（均值 {avg_score}）：{k_balance}，{attr_style}，受挑战时{challenge_stance}。"

    learn_summary = (
        f"自学与内驱探索 {len(learn_turns)} 轮，当前评分 {f4}"
        if learn_turns
        else ("具备自驱折腾与复盘迹象" if f4 >= 68 else "自学与非强派探索证据偏少")
    )

    return {
        "synthesis_mode": "RULE_FALLBACK",
        "facet_scores": facet_scores,
        "average_score": avg_score,
        "contradictions": [],
        "dev_ai_habits": {
            "summary": "；".join(habit_tags[:3]) or ("具备良好自测与 AI 复核意识" if f3 >= 70 else "开发与 AI 防坑习惯证据仍偏少"),
            "tags": habit_tags[:5],
        },
        "self_learning_profile": {
            "summary": learn_summary,
            "tags": ["自驱探索"] if f4 >= 68 else [],
        },
        "personality_collab": {
            "summary": "；".join(pers_tags[:3]) or f"{attr_style} · {challenge_stance}",
            "attribution_style": attr_style,
            "challenge_stance": challenge_stance,
            "tags": pers_tags[:5],
        },
        "knowledge_structure": {
            "summary": "；".join(know_tags[:3]) or k_balance,
            "fundamentals_vs_practice": k_balance,
            "fundamental_turns_count": len(fund_turns),
            "tags": know_tags[:4],
        },
        "overall_persona_summary": overall,
    }


def synthesize_final_person_portrait(
    gateway: OpenAICompatibleGateway | None,
    *,
    facet_ledger: dict[str, dict[str, Any]],
    turns: list[dict[str, Any]],
    flags: list[str],
    focus_level: FocusViolationLevel | str = FocusViolationLevel.CLEAN,
    ammo: dict[str, Any] | None = None,
    strict_llm: bool = False,
) -> dict[str, Any]:
    """完赛时由 LLM 通读整场全部对话 + 简历 + M6 摘要，生成带原话引证的终局人物侧写。"""
    base = build_person_portrait(facet_ledger, turns, flags, focus_level)
    if gateway is None or not gateway.is_configured or not turns:
        return base

    f_level = focus_level.value if isinstance(focus_level, FocusViolationLevel) else str(focus_level)
    ammo_d = ammo or {}
    payload = json.dumps(
        {
            "resume_excerpt": str(ammo_d.get("resume_excerpt") or "")[:2000],
            "exam_behavior_summary": str(ammo_d.get("exam_behavior_summary") or ""),
            "flags": list(flags),
            "focus_violation_level": f_level,
            "facet_ledger": facet_ledger,
            "turns": [
                {
                    "turn": t.get("turn"),
                    "intent_tag": t.get("intent_tag", ""),
                    "question": str(t.get("question", ""))[:320],
                    "answer": str(t.get("answer", ""))[:900],
                    "verdict": t.get("verdict", ""),
                    "bait_outcome": t.get("bait_outcome", "NONE"),
                    "note": str(t.get("note", ""))[:200],
                }
                for t in turns
            ],
        },
        ensure_ascii=False,
    )
    valid_facet_ids = {f["facet_id"] for f in FIVE_PORTRAIT_FACETS}
    data: dict[str, Any] | None = None
    raw_facets: dict[str, dict[str, Any]] = {}
    last_err: str = ""
    for attempt in range(2):
        req_payload = payload
        if attempt == 1:
            req_payload = (
                f"{payload}\n\n"
                "【补全重申】上一次返回字段不完整。本次必须完整返回："
                "全部 5 个 facet_scores（含 score/clarity/observations）、"
                "contradictions 数组（无矛盾返回 []）、"
                "dev_ai_habits.summary、self_learning_profile.summary、"
                "personality_collab.summary、knowledge_structure.summary、"
                "以及 overall_persona_summary。"
            )
        try:
            cand = gateway.chat_json(PRM_002_FINAL_PORTRAIT_PROMPT, req_payload, temperature=0.1)
        except (LLMTransientError, LLMGatewayError) as exc:
            last_err = str(exc)
            continue
        if not isinstance(cand, dict):
            last_err = f"非对象响应：{type(cand).__name__}"
            continue
        rf = {
            str(x.get("facet_id")): x
            for x in (cand.get("facet_scores") or [])
            if isinstance(x, dict) and str(x.get("facet_id")) in valid_facet_ids
        }
        section_summaries = sum(
            1
            for key in ("dev_ai_habits", "self_learning_profile", "personality_collab", "knowledge_structure")
            if isinstance(cand.get(key), dict) and str(cand[key].get("summary") or "").strip()
        )
        is_complete = (
            len(rf) >= 4
            and bool(str(cand.get("overall_persona_summary") or "").strip())
            and section_summaries >= 3
            and isinstance(cand.get("contradictions"), list)
        )
        if is_complete:
            data = cand
            raw_facets = rf
            break
        last_err = (
            f"返回字段不完整（facets={len(rf)}, sections={section_summaries}, "
            f"has_overall={bool(str(cand.get('overall_persona_summary') or '').strip())}, "
            f"has_contradictions={isinstance(cand.get('contradictions'), list)}）"
        )

    if data is None:
        if strict_llm:
            raise LLMTransientError(f"AI 终局人物侧写复盘暂不可用或返回字段不完整，会话已保留待重试：{last_err}")
        return base

    facet_scores: list[dict[str, Any]] = []
    for f in FIVE_PORTRAIT_FACETS:
        fid = f["facet_id"]
        fallback_item = next(item for item in base["facet_scores"] if item["facet_id"] == fid)
        llm_item = raw_facets.get(fid)
        if llm_item is not None:
            sc = round(max(0.0, min(100.0, float(llm_item.get("score", fallback_item["score"])))), 1)
            cl = round(max(0.0, min(1.0, float(llm_item.get("clarity", fallback_item["clarity"])))), 2)
            obs = [str(o).strip()[:180] for o in (llm_item.get("observations") or []) if str(o).strip()][:4]
            facet_scores.append(
                {
                    "facet_id": fid,
                    "label": f["short_label"],
                    "title": f["title"],
                    "score": sc,
                    "clarity": cl,
                    "observations": obs or fallback_item["observations"],
                }
            )
        else:
            facet_scores.append(fallback_item)

    avg_score = round(sum(item["score"] for item in facet_scores) / max(1, len(facet_scores)), 1)
    contradictions = [str(c).strip()[:220] for c in (data.get("contradictions") or []) if str(c).strip()][:6]
    dev_ai = data.get("dev_ai_habits") if isinstance(data.get("dev_ai_habits"), dict) else {}
    learn_p = data.get("self_learning_profile") if isinstance(data.get("self_learning_profile"), dict) else {}
    pers = data.get("personality_collab") if isinstance(data.get("personality_collab"), dict) else {}
    know = data.get("knowledge_structure") if isinstance(data.get("knowledge_structure"), dict) else {}

    attr_style = str(pers.get("attribution_style") or base["personality_collab"]["attribution_style"]).strip()
    if attr_style not in {"偏内归因", "偏外归因", "混合待观察"}:
        attr_style = base["personality_collab"]["attribution_style"]

    stance = str(pers.get("challenge_stance") or base["personality_collab"]["challenge_stance"]).strip()
    if stance not in {"有主见守底线", "易顺从迎合", "偏防御回避", "理性平和"}:
        stance = base["personality_collab"]["challenge_stance"]
    if "BAIT_SWALLOWED" in flags:
        stance = "易顺从迎合"
    elif "BAIT_DEFEATED" in flags and stance != "易顺从迎合":
        stance = "有主见守底线"

    k_balance = str(know.get("fundamentals_vs_practice") or base["knowledge_structure"]["fundamentals_vs_practice"]).strip()
    if k_balance not in {"实战与原理均衡扎实", "概念流畅但实操偏虚", "基础与设计深度偏弱", "实战可用，原理待补厚"}:
        k_balance = base["knowledge_structure"]["fundamentals_vs_practice"]

    overall = str(data.get("overall_persona_summary") or base["overall_persona_summary"]).strip()
    if (f_level == "CRITICAL" or "BAIT_SWALLOWED" in flags) and "风险" not in overall and "警惕" not in overall:
        overall = f"高风险提示（{f_level} / flags={','.join(flags) or '无'}）：{overall}"

    return {
        "synthesis_mode": "LLM_FINAL",
        "facet_scores": facet_scores,
        "average_score": avg_score,
        "contradictions": contradictions,
        "dev_ai_habits": {
            "summary": str(dev_ai.get("summary") or base["dev_ai_habits"]["summary"]).strip(),
            "tags": [str(x).strip()[:24] for x in (dev_ai.get("tags") or base["dev_ai_habits"]["tags"]) if str(x).strip()][:5],
        },
        "self_learning_profile": {
            "summary": str(learn_p.get("summary") or base["self_learning_profile"]["summary"]).strip(),
            "tags": [str(x).strip()[:24] for x in (learn_p.get("tags") or base["self_learning_profile"]["tags"]) if str(x).strip()][:5],
        },
        "personality_collab": {
            "summary": str(pers.get("summary") or base["personality_collab"]["summary"]).strip(),
            "attribution_style": attr_style,
            "challenge_stance": stance,
            "tags": [str(x).strip()[:24] for x in (pers.get("tags") or base["personality_collab"]["tags"]) if str(x).strip()][:5],
        },
        "knowledge_structure": {
            "summary": str(know.get("summary") or base["knowledge_structure"]["summary"]).strip(),
            "fundamentals_vs_practice": k_balance,
            "fundamental_turns_count": base["knowledge_structure"]["fundamental_turns_count"],
            "tags": [str(x).strip()[:24] for x in (know.get("tags") or base["knowledge_structure"]["tags"]) if str(x).strip()][:4],
        },
        "overall_persona_summary": overall,
    }
