# TRACE: M5-DEMO-01 / M5-DEMO-02 / M5-DEMO-03 -> docs/modules/M5-outbox-gate/functional.md
"""M5 四格沙盘可回放演示剧本。"""

from __future__ import annotations

from aihr.kernel.envelopes import (
    DemoRunResult,
    HandoffEventRecord,
    HandoffEventType,
    WorkflowStepTrace,
)

from .service import OutboxGateService

M5_DEMO_CATALOG: list[dict[str, str]] = [
    {
        "scenario_id": "M5-DEMO-01",
        "title": "灰区高分存疑候选人人工复核",
        "summary": "展示 PAUSED_GRAY_REVIEW 候选人如何进入人工复核队列，拍板通过后才进入待发笔试信箱。",
    },
    {
        "scenario_id": "M5-DEMO-02",
        "title": "APPROVAL_GATE 发信审批与笔试回流",
        "summary": "演示未批复前令牌处于 PENDING_APPROVAL 拒绝开考（409），批复后激活 SENT 并支持承接 M6 过线回流。",
    },
    {
        "scenario_id": "M5-DEMO-03",
        "title": "未验证回邮硬阻断与跨用途隔离",
        "summary": "展示邮箱未命中简历原文时强制置为 BLOCKED_INVALID_EMAIL，禁止发函与令牌混用。",
    },
]


def run_m5_demo(scenario_id: str, service: OutboxGateService) -> DemoRunResult:
    if scenario_id == "M5-DEMO-01":
        gray = service.store.list_gray_queue()
        return DemoRunResult(
            module_id="M5",
            scenario_id=scenario_id,
            title="灰区高分存疑候选人人工复核",
            upstream_inputs=[{"label": "M4 ScoringRouteEnvelope", "detail": "route_decision == PAUSED_GRAY_REVIEW"}],
            steps=[
                WorkflowStepTrace(seq=1, title="读取待复核灰区队列", status="PASS", detail=f"当前队列 {len(gray)} 条记录"),
                WorkflowStepTrace(seq=2, title="人工拍板门控", status="PASS", detail="approve_exam -> 生成待发笔试函；reject -> 礼貌归档且绝不签发令牌"),
            ],
            output_envelope={"gray_queue_count": len(gray), "sample": gray[:3]},
            emitted_events=[],
        )

    if scenario_id == "M5-DEMO-02":
        outbox = service.store.list_outbox()
        ev = HandoffEventRecord(
            event_id="evt_demo_m5_02",
            event_type=HandoffEventType.INVITATION_UPDATED,
            producer_module="M5",
            subject_id="cand_demo_m5_02",
            target_modules=["M6", "M7", "M10"],
            dispatch_status="SANDBOX_ISOLATED",
            detail="批复发送后状态切为 SENT，解锁 M6 笔试 / M7 面试准入",
        )
        return DemoRunResult(
            module_id="M5",
            scenario_id=scenario_id,
            title="APPROVAL_GATE 发信审批与笔试回流",
            upstream_inputs=[{"label": "M4 过线名单 + M6 笔试及格回流", "detail": "同一套发信安全门保护笔试与面试两类专属链接"}],
            steps=[
                WorkflowStepTrace(seq=1, title="APPROVAL_GATE 默认拦截", status="WARN", detail="未批复前为 PENDING_APPROVAL，直接访问 /exam/:token 返回 HTTP 409"),
                WorkflowStepTrace(seq=2, title="审批发信激活链接", status="PASS", detail=f"当前发件箱共 {len(outbox)} 封记录（默认本地安全发件箱）"),
                WorkflowStepTrace(seq=3, title="承接 M6 过线回流", status="PASS", detail="收到 exam.graded(passed=True) 自动生成 INTERVIEW 邀约草稿"),
            ],
            output_envelope={"outbox_count": len(outbox), "sample": [o.model_dump(mode="json") for o in outbox[:3]]},
            emitted_events=[ev],
        )

    if scenario_id == "M5-DEMO-03":
        return DemoRunResult(
            module_id="M5",
            scenario_id=scenario_id,
            title="未验证回邮硬阻断与跨用途隔离",
            upstream_inputs=[{"label": "M2 IdentityVault.email_verified", "detail": "仅当邮箱逐字出现在简历原文中才允许发送"}],
            steps=[
                WorkflowStepTrace(seq=1, title="未命中回邮硬阻断", status="BLOCKED", detail="email_verified == False -> 强制置为 BLOCKED_INVALID_EMAIL，禁止点击批准发送"),
                WorkflowStepTrace(seq=2, title="EXAM / INTERVIEW 令牌物理隔离", status="PASS", detail="HMAC 签名绑死用途域，拿笔试令牌打开面试页必报 HTTP 403"),
            ],
            output_envelope={"guardrail": "BLOCKED_INVALID_EMAIL + HMAC purpose domain separation"},
            emitted_events=[],
        )

    raise KeyError(f"未知的 M5 演示剧本：{scenario_id}")
