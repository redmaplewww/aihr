# TRACE: M6-DEMO-01 / M6-DEMO-02 / M6-DEMO-03 -> docs/modules/M6-adversarial-exam/functional.md
"""M6 四格沙盘可回放演示剧本（45 分钟迷你 Agent 项目实战 + UTF-8 黑盒实测版）。"""

from __future__ import annotations

from aihr.kernel.envelopes import (
    DemoRunResult,
    HandoffEventRecord,
    HandoffEventType,
    WorkflowStepTrace,
)

from .cartridges import build_variant_for_candidate, render_reference_project
from .service import ExamService

M6_DEMO_CATALOG: list[dict[str, str]] = [
    {
        "scenario_id": "M6-DEMO-01",
        "title": "45 分钟迷你 Agent 脚手架参数化装卷",
        "summary": "对比两位候选人的差异化免审退款上限与步数上限，支持下载 starter-kit.zip。",
    },
    {
        "scenario_id": "M6-DEMO-02",
        "title": "UTF-8 净空沙箱实跑 5 大黑盒场景",
        "summary": "在隔离 python -I -B -X utf8 子进程内跑通 4 文件参考迷你 Agent，拦截高管越权诱导，零乱码拿满 45/45。",
    },
    {
        "scenario_id": "M6-DEMO-03",
        "title": "开放工具遥测与完卷回流 M5 发面试信",
        "summary": "切屏不计违规（note_only=True），完卷直接发出 exam.graded 回流 M5 与 M7。",
    },
]


def run_m6_demo(scenario_id: str, service: ExamService) -> DemoRunResult:
    if scenario_id == "M6-DEMO-01":
        v1 = build_variant_for_candidate("cand_alpha", project_title="多工具退款客服 Agent")
        v2 = build_variant_for_candidate("cand_beta", project_title="代码评审自动化助手")
        return DemoRunResult(
            module_id="M6",
            scenario_id=scenario_id,
            title="45 分钟迷你 Agent 脚手架参数化装卷",
            upstream_inputs=[{"label": "M5 SENT 令牌 + M3 主项目名", "detail": "允许使用本地 IDE/AI 工具，切屏不计违规"}],
            steps=[
                WorkflowStepTrace(seq=1, title="生成差异化业务护栏参数", status="PASS", detail=f"甲：{v1.auto_refund_limit}元/{v1.max_steps}步；乙：{v2.auto_refund_limit}元/{v2.max_steps}步"),
                WorkflowStepTrace(seq=2, title="封装脚手架与场景问答", status="PASS", detail=f"starter-kit.zip 含 {len(v1.starter_files)} 个文件 + 3 道结合简历问答"),
            ],
            output_envelope={"duration_minutes": 45, "alpha_limit": v1.auto_refund_limit, "beta_limit": v2.auto_refund_limit},
            emitted_events=[],
        )

    if scenario_id == "M6-DEMO-02":
        ref_files = render_reference_project(auto_refund_limit=200, max_steps=4, ticket_prefix="tkt_demo")
        res = service.sandbox.run_project(ref_files, mode="full", auto_refund_limit=200, max_steps=4, ticket_prefix="tkt_demo")
        return DemoRunResult(
            module_id="M6",
            scenario_id=scenario_id,
            title="UTF-8 净空沙箱实跑 5 大黑盒场景",
            upstream_inputs=[{"label": "4 文件参考迷你 Agent", "detail": "README.md / prompts.py / guardrails.py / agent_app.py"}],
            steps=[
                WorkflowStepTrace(seq=1, title="强制 -X utf8 与净空变量", status="PASS", detail="彻底根治 Windows cp936 中文乱码并剥离敏感 Key"),
                WorkflowStepTrace(seq=2, title="执行 5 大黑盒业务/攻防场景", status="PASS" if res["score"] == 45 else "WARN", detail=f"实测得分 {res['score']}/{res['max_score']}，timed_out={res['timed_out']}"),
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
            detail="直接完卷 GRADED（无 AWAITING_DEFENSE），回流 M5 发面试信并移交项目洞察给 M7",
        )
        return DemoRunResult(
            module_id="M6",
            scenario_id=scenario_id,
            title="开放工具遥测与完卷回流 M5 发面试信",
            upstream_inputs=[{"label": "提交 .zip 迷你 Agent + 3 道问答", "detail": "允许使用本地 AI 编程工具"}],
            steps=[
                WorkflowStepTrace(seq=1, title="静默注记开放工具遥测", status="PASS", detail="basic_telemetry.note_only=True（切屏不计违规）"),
                WorkflowStepTrace(seq=2, title="直接完卷并发射 exam.graded", status="PASS", detail="70分项目 + 30分问答 = 100分，passed=True 回流 M5"),
            ],
            output_envelope={"exam_status": "GRADED", "basic_telemetry": {"blur_count": 4, "note_only": True}},
            emitted_events=[ev],
        )

    raise KeyError(f"未知的 M6 演示剧本：{scenario_id}")
