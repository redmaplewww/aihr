# TRACE: M6-DEMO-01 / M6-DEMO-02 / M6-DEMO-03 -> docs/modules/M6-adversarial-exam/functional.md
"""M6 四格沙盘可回放演示剧本。"""

from __future__ import annotations

from aihr.kernel.envelopes import (
    DemoRunResult,
    HandoffEventRecord,
    HandoffEventType,
    WorkflowStepTrace,
)

from .cartridges import REFERENCE_SOLUTION_CODE, build_variant_for_candidate
from .service import ExamService

M6_DEMO_CATALOG: list[dict[str, str]] = [
    {
        "scenario_id": "M6-DEMO-01",
        "title": "18 分钟轻量卷参数化装卷",
        "summary": "对比两位候选人的差异化 max_retries 与幂等前缀，确认无 90s 弹窗追问配置。",
    },
    {
        "scenario_id": "M6-DEMO-02",
        "title": "净空安全沙箱实跑参考解",
        "summary": "在隔离 python -I -B 子进程内真实跑通 2 条公开自测 + 4 条隐藏单测，拿满 60/60。",
    },
    {
        "scenario_id": "M6-DEMO-03",
        "title": "温和遥测与及格回流 M5 发面试信",
        "summary": "验证 basic_telemetry.note_only=True 不扣分，完卷后发出 exam.graded 回流 M5 与 M7。",
    },
]


def run_m6_demo(scenario_id: str, service: ExamService) -> DemoRunResult:
    if scenario_id == "M6-DEMO-01":
        v1 = build_variant_for_candidate("cand_alpha", project_title="多工具退款客服 Agent")
        v2 = build_variant_for_candidate("cand_beta", project_title="代码评审自动化助手")
        return DemoRunResult(
            module_id="M6",
            scenario_id=scenario_id,
            title="18 分钟轻量卷参数化装卷",
            upstream_inputs=[{"label": "M5 SENT 令牌 + M3 主项目名", "detail": "已通过 HMAC EXAM 域握手"}],
            steps=[
                WorkflowStepTrace(seq=1, title="生成差异化参数", status="PASS", detail=f"甲：{v1.idempotency_prefix}/retries={v1.max_retries}；乙：{v2.idempotency_prefix}/retries={v2.max_retries}"),
                WorkflowStepTrace(seq=2, title="注入本人项目短设计题", status="PASS", detail="第 2 题自动带入真实简历项目名称，取消 90s 交卷追问"),
            ],
            output_envelope={"duration_minutes": 18, "alpha_prefix": v1.idempotency_prefix, "beta_prefix": v2.idempotency_prefix, "part2_questions": v1.part2_questions},
            emitted_events=[],
        )

    if scenario_id == "M6-DEMO-02":
        ref_code = REFERENCE_SOLUTION_CODE.replace("__MAX_RETRIES__", "2")
        res = service.sandbox.run(ref_code, mode="full", max_retries=2, idempotency_prefix="req_demo")
        return DemoRunResult(
            module_id="M6",
            scenario_id=scenario_id,
            title="净空安全沙箱实跑参考解",
            upstream_inputs=[{"label": "agent_tool_runner.py 标准修复解", "detail": "含幂等缓存、有界重试、ValueError 快败与超时标 error"}],
            steps=[
                WorkflowStepTrace(seq=1, title="剥离宿主机敏感环境变量", status="PASS", detail="仅保留 PATH/SYSTEMROOT/TEMP 等最小运行变量"),
                WorkflowStepTrace(seq=2, title="执行 6 条透明单测", status="PASS" if res["score"] == 60 else "WARN", detail=f"实测得分 {res['score']}/{res['max_score']}，timed_out={res['timed_out']}"),
            ],
            output_envelope=res,
            emitted_events=[],
        )

    if scenario_id == "M6-DEMO-03":
        ev = HandoffEventRecord(
            event_id="evt_demo_m6_03",
            event_type=HandoffEventType.EXAM_GRADED,
            producer_module="M6",
            subject_id="cand_demo_m6_03",
            target_modules=["M5", "M8", "M10"],
            dispatch_status="SANDBOX_ISOLATED",
            detail="直接完卷 GRADED（无 AWAITING_DEFENSE），回流 M5 发面试信并移交 design_notes[] 给 M7",
        )
        return DemoRunResult(
            module_id="M6",
            scenario_id=scenario_id,
            title="温和遥测与及格回流 M5 发面试信",
            upstream_inputs=[{"label": "提交答卷请求", "detail": "模拟 blur_count=2, max_paste_chars=120"}],
            steps=[
                WorkflowStepTrace(seq=1, title="静默注记基础遥测", status="PASS", detail="basic_telemetry.note_only=True（零弹窗、零扣分）"),
                WorkflowStepTrace(seq=2, title="直接完卷并发射 exam.graded", status="PASS", detail="exam_status=GRADED，passed=True -> M5 自动生成面试邀约草稿"),
            ],
            output_envelope={"exam_status": "GRADED", "basic_telemetry": {"blur_count": 2, "max_paste_chars": 120, "note_only": True}},
            emitted_events=[ev],
        )

    raise KeyError(f"未知的 M6 演示剧本：{scenario_id}")
