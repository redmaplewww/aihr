# TRACE: M6-TC-01..04 -> docs/modules/M6-adversarial-exam/implementation.md
from __future__ import annotations

import json
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from aihr.app import create_app
from aihr.config import AIHRSettings
from aihr.kernel.envelopes import ForensicLedgerEnvelope, InvitationTokenEnvelope
from aihr.kernel.llm_gateway import OpenAICompatibleGateway
from aihr.kernel.security import sign_purpose_token
from aihr.modules.m6_adversarial_exam.cartridges import REFERENCE_SOLUTION_CODE, STARTER_CODE_TEMPLATE


def _issue_exam_token(app: object, cid: str, status: str = "SENT", secret: str = "sec_m6") -> str:
    tok = sign_purpose_token({"candidate_id": cid, "job_slug": "ai-agent-engineer"}, "EXAM", secret)
    app.state.depot.publish_envelope(
        "InvitationTokenEnvelope",
        f"{cid}:EXAM",
        status,
        "M5",
        InvitationTokenEnvelope(
            outbox_id=f"obx_{cid}",
            candidate_id=cid,
            job_slug="ai-agent-engineer",
            invite_type="EXAM",
            outbox_status=status,  # type: ignore[arg-type]
            signed_token=tok,
            workbench_path=f"/exam/{tok}",
        ),
    )
    return tok


def _mock_grader() -> OpenAICompatibleGateway:
    body = {
        "total_score": 32,
        "breakdown": {"Q1": 12, "Q2": 11, "Q3": 9},
        "design_notes": ["采用有界重试 3 次 + 15s 超时", "上线前测 503 与幂等重放"],
        "feedback": "思路清晰可执行",
    }
    return OpenAICompatibleGateway(
        api_key="k",
        model="m",
        transport=httpx.MockTransport(lambda _r: httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(body, ensure_ascii=False)}}]})),
    )


def test_m6_tc_01_02_03_04_full_18m_lightweight_exam(tmp_path: Path) -> None:
    app = create_app(
        AIHRSettings(db_path=tmp_path / "m6.sqlite3", token_secret="sec_m6"),
        llm_gateway=_mock_grader(),
    )
    client = TestClient(app)

    # PENDING_APPROVAL 返回 409
    pending_tok = _issue_exam_token(app, "c_pend", status="PENDING_APPROVAL")
    assert client.post(f"/api/m6/sessions/{pending_tok}/start").status_code == 409

    # 预置 M3 项目标题验证第 2 题带入本人项目
    app.state.depot.publish_envelope(
        "ForensicLedgerEnvelope",
        "c_alpha",
        "LLM_FULL_REVIEW",
        "M3",
        ForensicLedgerEnvelope(
            candidate_id="c_alpha",
            job_slug="ai-agent-engineer",
            mandatory_five_reviews={"_primary_project_title": "企业工单智能代理"},
        ),
    )
    tok_a = _issue_exam_token(app, "c_alpha", status="SENT")
    tok_b = _issue_exam_token(app, "c_beta", status="SENT")
    sa = client.post(f"/api/m6/sessions/{tok_a}/start").json()
    sb = client.post(f"/api/m6/sessions/{tok_b}/start").json()
    assert sa["duration_minutes"] == 18
    assert sa["idempotency_prefix"] != sb["idempotency_prefix"]
    assert "企业工单智能代理" in sa["part2_questions"][0]["prompt"]

    # 净空环境变量（smoke 通过）与无限重试超时强杀（full HID-2 触发）
    leak_code = STARTER_CODE_TEMPLATE.replace("__MAX_RETRIES__", "2") + "\nimport os\nassert not os.environ.get('AIHR_LLM_API_KEY')\n"
    smoke_env = app.state.m6_service.sandbox.run(leak_code, mode="smoke")
    assert smoke_env["error"] == "" and smoke_env["score"] == 20.0
    full_timeout = app.state.m6_service.sandbox.run(leak_code, mode="full")
    assert full_timeout["timed_out"] is True  # 起始代码缺陷 B 无限重试被超时强杀

    # 提交满分修复代码 + 短设计 -> 直接 GRADED，无 90s AWAITING_DEFENSE
    ref = REFERENCE_SOLUTION_CODE.replace("__MAX_RETRIES__", str(sa["max_retries"]))
    sub = client.post(
        f"/api/m6/sessions/{tok_a}/submit",
        json={
            "code": ref,
            "design_answers": {"Q1": "停驻重试态不误判", "Q2": "最大步数6步+预算上限", "Q3": "先测503与重复调用"},
            "blur_count": 2,
            "max_paste_chars": 150,
        },
    )
    assert sub.status_code == 200
    body = sub.json()
    assert body["exam_status"] == "GRADED"
    assert body["exam_status"] != "AWAITING_DEFENSE"
    assert body["part1_code_score"] == 60.0
    assert body["part2_design_score"] == 32.0
    assert body["passed"] is True
    assert body["basic_telemetry"]["note_only"] is True
    assert body["design_notes"]

    for sid in ("M6-DEMO-01", "M6-DEMO-02", "M6-DEMO-03"):
        assert client.post(f"/api/m6/demos/{sid}").status_code == 200

    # 管理端电子试卷与红笔批改只读接口
    papers_resp = client.get("/api/m6/admin/papers")
    assert papers_resp.status_code == 200
    assert papers_resp.json()["count"] >= 2
    paper_a = client.get("/api/m6/admin/papers/c_alpha")
    assert paper_a.status_code == 200
    p_data = paper_a.json()
    assert p_data["submitted_code"] == ref
    assert p_data["submitted_design_answers"]["Q1"] == "停驻重试态不误判"
    assert len(p_data["cases"]) >= 4
    assert p_data["design_breakdown"]["Q1"] == 12
    assert client.get("/api/m6/admin/papers/not_exist_cid").status_code == 404
