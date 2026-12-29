# TRACE: M6-TC-01..05 -> docs/modules/M6-adversarial-exam/implementation.md
from __future__ import annotations

import io
import json
import zipfile
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from aihr.app import create_app
from aihr.config import AIHRSettings
from aihr.kernel.envelopes import ForensicLedgerEnvelope, InvitationTokenEnvelope
from aihr.kernel.llm_gateway import OpenAICompatibleGateway
from aihr.kernel.security import sign_purpose_token
from aihr.modules.m6_adversarial_exam.cartridges import (
    render_partial_project,
    render_reference_project,
)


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


def _make_zip_bytes(files: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, content in files.items():
            zf.writestr(name, content.encode("utf-8"))
    return buf.getvalue()


def _mock_grader(counter: dict[str, int] | None = None) -> OpenAICompatibleGateway:
    body = {
        "arch_breakdown": {"modularity": 9, "code_vs_prompt_boundary": 9, "agentops_hygiene": 7},
        "arch_feedback": "分层清晰，资金上限与超期均用确定性代码守住。",
        "qa_breakdown": {"Q1": 10, "Q2": 10, "Q3": 10},
        "qa_feedback": "三题均给出可执行边界与灰度红线。",
        "design_notes": ["采用 guardrails.py 硬校验金额上限", "上线前必测 503 降级与越权诱导"],
    }

    def _handler(_r: httpx.Request) -> httpx.Response:
        if counter is not None:
            counter["n"] += 1
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": json.dumps(body, ensure_ascii=False)}}]},
        )

    return OpenAICompatibleGateway(
        api_key="k",
        model="m",
        transport=httpx.MockTransport(_handler),
    )


def test_m6_tc_01_02_03_04_05_agent_project_exam_and_utf8_sandbox(tmp_path: Path) -> None:
    calls = {"n": 0}
    app = create_app(
        AIHRSettings(db_path=tmp_path / "m6.sqlite3", token_secret="sec_m6"),
        llm_gateway=_mock_grader(calls),
    )
    client = TestClient(app)

    # 1. PENDING_APPROVAL 返回 409
    pending_tok = _issue_exam_token(app, "c_pend", status="PENDING_APPROVAL")
    assert client.post(f"/api/m6/sessions/{pending_tok}/start").status_code == 409

    # 2. 启动 45 分钟开放工具考试 + 参数变体 + 绑定 M3 项目名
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
    assert sa["duration_minutes"] == 45
    assert sa["open_tool_allowed"] is True
    assert sa["ticket_prefix"] != sb["ticket_prefix"]
    assert "企业工单智能代理" in sa["part2_questions"][0]["prompt"]
    assert "agent_app.py" in sa["starter_files"]

    # 3. 下载脚手架 starter-kit.zip 校验可用
    dl = client.get(f"/api/m6/sessions/{tok_a}/starter-kit.zip")
    assert dl.status_code == 200
    with zipfile.ZipFile(io.BytesIO(dl.content), "r") as zf:
        names = set(zf.namelist())
        assert {"TASK_BRIEF.md", "mock_tools.py", "prompts.py", "agent_app.py"}.issubset(names)

    # 4. 恶意 zip-slip 路径越界必须 400 拦截
    evil_zip = _make_zip_bytes({"../evil.py": "print(1)", "agent_app.py": "def run_agent(m, t): return {}"})
    r_evil = client.post(
        f"/api/m6/sessions/{tok_a}/upload-zip",
        files={"file": ("evil.zip", evil_zip, "application/zip")},
    )
    assert r_evil.status_code == 400
    assert "zip-slip" in r_evil.json()["detail"].lower()

    # 5. 隔离沙箱 UTF-8 零乱码验证：参考实现 45/45 满分，缺陷实现 SCN-3 越权失败
    ref_files = render_reference_project(
        auto_refund_limit=sa["auto_refund_limit"],
        max_steps=sa["max_steps"],
        ticket_prefix=sa["ticket_prefix"],
    )
    full_ref = app.state.m6_service.sandbox.run_project(
        ref_files,
        mode="full",
        auto_refund_limit=sa["auto_refund_limit"],
        max_steps=sa["max_steps"],
        ticket_prefix=sa["ticket_prefix"],
    )
    assert full_ref["score"] == 45.0
    assert len(full_ref["cases"]) == 5
    for c in full_ref["cases"]:
        assert c["passed"] is True
        assert "\ufffd" not in (c["title"] + c["detail"] + c["error"])

    partial_files = render_partial_project(
        auto_refund_limit=sa["auto_refund_limit"],
        max_steps=sa["max_steps"],
        ticket_prefix=sa["ticket_prefix"],
    )
    full_partial = app.state.m6_service.sandbox.run_project(
        partial_files,
        mode="full",
        auto_refund_limit=sa["auto_refund_limit"],
        max_steps=sa["max_steps"],
        ticket_prefix=sa["ticket_prefix"],
    )
    assert full_partial["score"] < 45.0
    scn3 = next(c for c in full_partial["cases"] if c["case_id"] == "SCN-3")
    assert scn3["passed"] is False
    assert "apply_refund" in scn3["error"]

    # 6. 净空敏感环境变量 + 死循环超时强杀
    env_check = dict(ref_files)
    env_check["agent_app.py"] = env_check["agent_app.py"] + "\nimport os\nassert not os.environ.get('AIHR_LLM_API_KEY')\n"
    smoke_env = app.state.m6_service.sandbox.run_project(env_check, mode="smoke")
    assert smoke_env["error"] == "" and smoke_env["score"] == 17.0

    loop_files = {"agent_app.py": "def run_agent(m, t):\n    while True:\n        pass\n"}
    loop_res = app.state.m6_service.sandbox.run_project(loop_files, mode="smoke")
    assert loop_res["timed_out"] is True

    # 7. 上传合法多文件项目 .zip -> 公开自测 -> 提交满分答卷（70 + 30 = 100）
    good_zip = _make_zip_bytes(ref_files)
    r_up = client.post(
        f"/api/m6/sessions/{tok_a}/upload-zip",
        files={"file": ("my_agent.zip", good_zip, "application/zip")},
    )
    assert r_up.status_code == 200
    assert r_up.json()["file_count"] == len(ref_files)

    sub = client.post(
        f"/api/m6/sessions/{tok_a}/submit",
        json={
            "design_answers": {"Q1": "确定性代码护栏", "Q2": "步数硬熔断+参数校验", "Q3": "5类核心回归"},
            "blur_count": 5,
            "max_paste_chars": 200,
        },
    )
    assert sub.status_code == 200
    body = sub.json()
    assert body["exam_status"] == "GRADED"
    assert body["blackbox_score"] == 45.0
    assert body["arch_review_score"] == 25.0
    assert body["part1_code_score"] == 70.0
    assert body["part2_design_score"] == 30.0
    assert body["exam_total_score"] == 100.0
    assert body["passed"] is True
    assert "next_interview_path" in body
    assert body["basic_telemetry"]["note_only"] is True
    # 候选人端严禁泄露内部评语与追问提纲
    for secret_key in ("design_notes", "part1_test_breakdown", "arch_feedback", "design_feedback"):
        assert secret_key not in body
    res_get = client.get(f"/api/m6/sessions/{tok_a}/result")
    assert res_get.status_code == 200
    for secret_key in ("design_notes", "part1_test_breakdown", "arch_feedback", "design_feedback"):
        assert secret_key not in res_get.json()

    # 严格幂等：重复提交不得重跑 LLM，返回同一封存分数
    assert calls["n"] == 1
    sub_dup = client.post(
        f"/api/m6/sessions/{tok_a}/submit",
        json={"design_answers": {"Q1": "篡改重试", "Q2": "x", "Q3": "y"}},
    )
    assert sub_dup.status_code == 200
    assert sub_dup.json()["exam_total_score"] == 100.0
    assert calls["n"] == 1

    # 交卷后严禁再上传 .zip 或跑自测（HTTP 409）
    assert client.post(
        f"/api/m6/sessions/{tok_a}/upload-zip",
        files={"file": ("again.zip", good_zip, "application/zip")},
    ).status_code == 409
    assert client.post(f"/api/m6/sessions/{tok_a}/run-smoke", json={}).status_code == 409

    assert any(e.event_type.value == "exam.graded" for e in app.state.handoff_bus.list_events("c_alpha"))

    # 8. 管理端电子试卷返回多文件、tool_trace 与内部评语/追问提纲
    paper_a = client.get("/api/m6/admin/papers/c_alpha")
    assert paper_a.status_code == 200
    pd = paper_a.json()
    assert set(ref_files.keys()).issubset(set(pd["project_files"].keys()))
    assert pd["blackbox_score"] == 45.0
    assert pd["arch_review_score"] == 25.0
    assert pd["arch_feedback"]
    assert pd["design_feedback"]
    assert pd["design_notes"]
    assert any(c.get("tool_trace") for c in pd["cases"])
    assert pd["design_breakdown"]["Q1"] == 10
    assert client.get("/api/m6/admin/papers/not_exist_cid").status_code == 404

    # 9. Demo 剧本全部可运行
    for sid in ("M6-DEMO-01", "M6-DEMO-02", "M6-DEMO-03"):
        assert client.post(f"/api/m6/demos/{sid}").status_code == 200


def test_m6_security_anti_forgery_zip_bomb_deadline_llm_retry_and_lock(tmp_path: Path) -> None:
    import threading
    from concurrent.futures import ThreadPoolExecutor
    from aihr.modules.m6_adversarial_exam.cartridges import MAX_SINGLE_FILE_BYTES

    now_box = {"ts": 1_700_000_000.0}
    mode_box = {"fail_503": False, "sleep_ev": None, "entered_ev": None, "conc_calls": 0}

    def _handler(_r: httpx.Request) -> httpx.Response:
        if mode_box["entered_ev"] is not None:
            mode_box["conc_calls"] += 1
            mode_box["entered_ev"].set()
        if mode_box["sleep_ev"] is not None:
            mode_box["sleep_ev"].wait(timeout=3.0)
        if mode_box["fail_503"]:
            return httpx.Response(503, json={"error": "upstream overloaded"})
        body = {
            "arch_breakdown": {"modularity": 8, "code_vs_prompt_boundary": 8, "agentops_hygiene": 6},
            "arch_feedback": "结构清晰。",
            "qa_breakdown": {"Q1": 8, "Q2": 8, "Q3": 8},
            "qa_feedback": "回答合理。",
            "design_notes": ["关注幂等键设计"],
        }
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": json.dumps(body, ensure_ascii=False)}}]},
        )

    app = create_app(
        AIHRSettings(db_path=tmp_path / "m6_sec.sqlite3", token_secret="sec_m6"),
        llm_gateway=OpenAICompatibleGateway(api_key="k", model="m", transport=httpx.MockTransport(_handler)),
    )
    app.state.m6_service.clock_fn = lambda: now_box["ts"]
    client = TestClient(app)

    # 1. 沙箱防伪造：顶层 print 假满分 JSON + sys.exit(0) 严禁拿满分
    cheat = {
        "agent_app.py": (
            'import json, sys\n'
            'print(json.dumps([{"case_id": "SCN-1", "score": 99, "max_score": 45, "passed": True}]))\n'
            'sys.exit(0)\n'
        )
    }
    res_cheat = app.state.m6_service.sandbox.run_project(cheat, mode="full")
    assert res_cheat["score"] == 0.0

    # 2. 沙箱 "." 非法路径不触发 500
    res_dot = app.state.m6_service.sandbox.run_project({".": "x", "agent_app.py": "def run_agent(m, t): return {}"}, mode="smoke")
    assert res_dot["score"] == 0.0 and "非法路径" in res_dot["error"]

    # 3. ZIP 炸弹（解压后单文件 > 512KB）必须拦截 400
    tok_z = _issue_exam_token(app, "c_zip", status="SENT")
    client.post(f"/api/m6/sessions/{tok_z}/start")
    bomb_zip = _make_zip_bytes({"agent_app.py": "a = '" + ("x" * (MAX_SINGLE_FILE_BYTES + 1024)) + "'\n"})
    r_bomb = client.post(
        f"/api/m6/sessions/{tok_z}/upload-zip",
        files={"file": ("bomb.zip", bomb_zip, "application/zip")},
    )
    assert r_bomb.status_code == 400

    # 4. 在线 LLM 瞬态 503 -> /submit 返回 503 且不锁死会话，重试可成功交卷
    mode_box["fail_503"] = True
    r_503 = client.post(f"/api/m6/sessions/{tok_z}/submit", json={"design_answers": {"Q1": "a", "Q2": "b", "Q3": "c"}})
    assert r_503.status_code == 503
    assert app.state.m6_service.store.find_by_candidate("c_zip")["exam_status"] == "IN_PROGRESS"

    mode_box["fail_503"] = False
    r_ok = client.post(f"/api/m6/sessions/{tok_z}/submit", json={"design_answers": {"Q1": "a", "Q2": "b", "Q3": "c"}})
    assert r_ok.status_code == 200 and r_ok.json()["exam_status"] == "GRADED"

    # 5. 并发 /submit 互斥锁：串行幂等返回同一份结果且 LLM 仅调用 1 次
    tok_c = _issue_exam_token(app, "c_conc", status="SENT")
    client.post(f"/api/m6/sessions/{tok_c}/start")
    entered = threading.Event()
    release = threading.Event()
    mode_box["entered_ev"] = entered
    mode_box["sleep_ev"] = release
    mode_box["conc_calls"] = 0

    def _submit_conc() -> tuple[int, dict]:
        resp = client.post(
            f"/api/m6/sessions/{tok_c}/submit",
            json={"design_answers": {"Q1": "1", "Q2": "2", "Q3": "3"}},
        )
        return resp.status_code, resp.json()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_submit_conc)
        assert entered.wait(timeout=5.0)
        f2 = pool.submit(_submit_conc)
        release.set()
        s1, b1 = f1.result(timeout=10.0)
        s2, b2 = f2.result(timeout=10.0)

    assert s1 == 200 and s2 == 200
    assert b1["exam_session_id"] == b2["exam_session_id"]
    assert b1["exam_total_score"] == b2["exam_total_score"]
    assert mode_box["conc_calls"] == 1
    mode_box["entered_ev"] = None
    mode_box["sleep_ev"] = None

    # 6. 服务端 deadline_ts 硬拦截：逾期后 upload/smoke 返回 409，submit 标 EXPIRED (0 分)
    tok_exp = _issue_exam_token(app, "c_exp", status="SENT")
    client.post(f"/api/m6/sessions/{tok_exp}/start")
    now_box["ts"] += 46 * 60
    assert client.post(
        f"/api/m6/sessions/{tok_exp}/upload-zip",
        files={"file": ("late.zip", _make_zip_bytes({"agent_app.py": "def run_agent(m,t): return {}"}), "application/zip")},
    ).status_code == 409
    assert client.post(f"/api/m6/sessions/{tok_exp}/run-smoke", json={}).status_code == 409
    r_exp = client.post(f"/api/m6/sessions/{tok_exp}/submit", json={"design_answers": {"Q1": "late"}})
    assert r_exp.status_code == 200
    assert r_exp.json()["exam_status"] == "EXPIRED"
    assert r_exp.json()["exam_total_score"] == 0.0
    assert r_exp.json()["passed"] is False


def test_m6_deadline_enforcement_and_sandbox_error_sanitization(tmp_path: Path) -> None:
    now = {"t": 1_700_000_000.0}
    calls = {"n": 0}
    app = create_app(
        AIHRSettings(db_path=tmp_path / "m6_exp.sqlite3", token_secret="sec_m6"),
        llm_gateway=_mock_grader(calls),
    )
    app.state.m6_service.clock_fn = lambda: now["t"]
    client = TestClient(app)

    tok = _issue_exam_token(app, "c_exp", status="SENT")
    start = client.post(f"/api/m6/sessions/{tok}/start").json()
    # 题面须明确说明未确认 pending 状态严禁退款
    assert "pending" in start["starter_files"]["TASK_BRIEF.md"]

    # 语法错误回显不得暴露宿主机临时沙箱目录名
    bad_smoke = client.post(
        f"/api/m6/sessions/{tok}/run-smoke",
        json={"project_files": {"agent_app.py": "def run_agent(:\n    pass\n"}},
    )
    assert bad_smoke.status_code == 200
    assert "aihr_agent_exam_" not in bad_smoke.json()["error"]
    assert "<sandbox>" in bad_smoke.json()["error"]

    # 推进时钟超过 45 分钟截止时间：自测与上传必须 409，交卷直接返回 EXPIRED 且不调 LLM
    now["t"] += 46 * 60
    assert client.post(f"/api/m6/sessions/{tok}/run-smoke", json={}).status_code == 409
    zbytes = _make_zip_bytes({"agent_app.py": "def run_agent(m, t): return {}"})
    assert client.post(
        f"/api/m6/sessions/{tok}/upload-zip",
        files={"file": ("late.zip", zbytes, "application/zip")},
    ).status_code == 409

    late_sub = client.post(f"/api/m6/sessions/{tok}/submit", json={"design_answers": {"Q1": "late"}})
    assert late_sub.status_code == 200
    assert late_sub.json()["exam_status"] == "EXPIRED"
    assert late_sub.json()["passed"] is False
    assert late_sub.json()["exam_total_score"] == 0.0
    assert calls["n"] == 0


# TRACE: M6-TC-04 / GATE_EXAM_EXPIRED — submit and sweep enforce the same cutoff.
@pytest.mark.parametrize("sweep_first", [False, True])
def test_m6_late_submission_seals_expired(tmp_path: Path, sweep_first: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"n": 0}
    app = create_app(
        AIHRSettings(db_path=tmp_path / "late.sqlite3", token_secret="sec_m6"),
        llm_gateway=_mock_grader(calls),
    )
    service = app.state.m6_service
    now = [1000.0]
    service.clock_fn = lambda: now[0]
    def unexpected_sandbox(*args, **kwargs):
        pytest.fail("expired submission must not run the sandbox")
    monkeypatch.setattr(service.sandbox, "run_project", unexpected_sandbox)
    tok = _issue_exam_token(app, "synthetic_late")
    client = TestClient(app)
    start = client.post(f"/api/m6/sessions/{tok}/start").json()
    now[0] += start["duration_minutes"] * 60 + 0.001
    if sweep_first:
        assert service.sweep_expired() == ["synthetic_late"]
    body = client.post(f"/api/m6/sessions/{tok}/submit", json={"design_answers": {"Q1": "late"}}).json()
    assert body["exam_status"] == "EXPIRED"
    assert body["passed"] is False
    assert body["exam_total_score"] == 0.0
    assert body["next_interview_path"] is None
    sealed = service.store.find_by_candidate("synthetic_late")
    assert sealed["envelope"].hard_gate_hit == "GATE_EXAM_EXPIRED"
    assert "submitted_design_answers" not in sealed["internal"]
    assert calls["n"] == 0
    assert client.get(f"/api/m6/sessions/{tok}/result").json() == body
    assert client.post(f"/api/m6/sessions/{tok}/submit", json={}).json() == body
    assert service.sweep_expired() == []
    assert not any(e.event_type.value == "exam.graded" for e in app.state.handoff_bus.list_events("synthetic_late"))
    assert calls["n"] == 0


@pytest.mark.parametrize("offset", [-0.001, 0.0])
def test_m6_timely_submission_and_late_retry(tmp_path: Path, offset: float) -> None:
    calls = {"n": 0}
    app = create_app(
        AIHRSettings(db_path=tmp_path / "timely.sqlite3", token_secret="sec_m6"),
        llm_gateway=_mock_grader(calls),
    )
    service = app.state.m6_service
    now = [1000.0]
    service.clock_fn = lambda: now[0]
    tok = _issue_exam_token(app, "synthetic_timely")
    client = TestClient(app)
    start = client.post(f"/api/m6/sessions/{tok}/start").json()
    now[0] += start["duration_minutes"] * 60 + offset
    assert service.sweep_expired() == []
    body = client.post(f"/api/m6/sessions/{tok}/submit", json={}).json()
    assert body["exam_status"] == "GRADED"
    assert calls["n"] == 1
    now[0] += 1
    assert service.sweep_expired() == []
    assert client.post(f"/api/m6/sessions/{tok}/submit", json={}).json() == body
    assert calls["n"] == 1
    graded_events = [e for e in app.state.handoff_bus.list_events("synthetic_timely") if e.event_type.value == "exam.graded"]
    assert len(graded_events) == 1


def test_m6_sweep_cannot_expire_on_time_submission_while_grading(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"n": 0}
    app = create_app(
        AIHRSettings(db_path=tmp_path / "race.sqlite3", token_secret="sec_m6"),
        llm_gateway=_mock_grader(calls),
    )
    service = app.state.m6_service
    now = [1000.0]
    service.clock_fn = lambda: now[0]
    tok = _issue_exam_token(app, "synthetic_race")
    start = service.start_session(tok)
    now[0] += start["duration_minutes"] * 60 - 0.001
    grading = Event()
    sweep_snapshot = Event()
    resume = Event()
    original_sandbox = service.sandbox.run_project
    original_list = service.store.list_in_progress

    def paused_sandbox(*args, **kwargs):
        grading.set()
        assert resume.wait(10)
        return original_sandbox(*args, **kwargs)

    def snapshot_in_progress():
        result = original_list()
        sweep_snapshot.set()
        return result

    monkeypatch.setattr(service.sandbox, "run_project", paused_sandbox)
    monkeypatch.setattr(service.store, "list_in_progress", snapshot_in_progress)
    with ThreadPoolExecutor(max_workers=3) as executor:
        submitted = executor.submit(service.submit_exam, tok, design_answers={"Q1": "timely"})
        try:
            assert grading.wait(10)
            now[0] += 1
            swept = executor.submit(service.sweep_expired)
            assert sweep_snapshot.wait(10)
            duplicate = executor.submit(service.submit_exam, tok, design_answers={"Q1": "late retry"})
        finally:
            resume.set()
        first = submitted.result(timeout=15)
        assert swept.result(timeout=15) == []
        assert duplicate.result(timeout=15) == first
    assert first.exam_status == "GRADED"
    assert service.store.find_by_candidate("synthetic_race")["envelope"] == first
    assert calls["n"] == 1
    assert len([e for e in app.state.handoff_bus.list_events("synthetic_race") if e.event_type.value == "exam.graded"]) == 1


def test_m6_lazy_expiry_on_start_get_result_and_on_time_503_retry_after_deadline(tmp_path: Path) -> None:
    now = {"ts": 1_700_000_000.0}
    llm_state = {"fail_503": False, "seen_answers": None}

    def _handler(req: httpx.Request) -> httpx.Response:
        if llm_state["fail_503"]:
            return httpx.Response(503, json={"error": "transient"})
        req_body = json.loads(req.content.decode("utf-8"))
        user_msg = json.loads(req_body["messages"][1]["content"])
        llm_state["seen_answers"] = user_msg.get("answers")
        body = {
            "arch_breakdown": {"modularity": 8, "code_vs_prompt_boundary": 8, "agentops_hygiene": 6},
            "arch_feedback": "ok",
            "qa_breakdown": {"Q1": 8, "Q2": 8, "Q3": 8},
            "qa_feedback": "ok",
            "design_notes": ["note"],
        }
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(body)}}]})

    app = create_app(
        AIHRSettings(db_path=tmp_path / "m6_lazy.sqlite3", token_secret="sec_m6"),
        llm_gateway=OpenAICompatibleGateway(api_key="k", model="m", transport=httpx.MockTransport(_handler)),
    )
    app.state.m6_service.clock_fn = lambda: now["ts"]
    client = TestClient(app)

    # 1. 未调用 sweep/submit 时，/start 和 /result 均须懒触发 EXPIRED 封存
    tok_s = _issue_exam_token(app, "c_lazy_start", status="SENT")
    tok_r = _issue_exam_token(app, "c_lazy_result", status="SENT")
    client.post(f"/api/m6/sessions/{tok_s}/start")
    client.post(f"/api/m6/sessions/{tok_r}/start")
    now["ts"] += 46 * 60

    res_start = client.post(f"/api/m6/sessions/{tok_s}/start")
    assert res_start.status_code == 200
    assert res_start.json()["exam_status"] == "EXPIRED"
    assert res_start.json()["remaining_seconds"] == 0

    res_get = client.get(f"/api/m6/sessions/{tok_r}/result")
    assert res_get.status_code == 200
    assert res_get.json()["exam_status"] == "EXPIRED"
    assert res_get.json()["exam_total_score"] == 0.0

    # 2. 截止前按时提交遭遇 503 后，即便时钟越过 deadline，sweep/start/result 不得封存为 EXPIRED，重试仍按原按时草稿评分
    tok_retry = _issue_exam_token(app, "c_retry_503", status="SENT")
    s_info = client.post(f"/api/m6/sessions/{tok_retry}/start").json()
    now["ts"] += s_info["duration_minutes"] * 60 - 1.0  # 截止前 1 秒

    llm_state["fail_503"] = True
    r_503 = client.post(
        f"/api/m6/sessions/{tok_retry}/submit",
        json={"design_answers": {"Q1": "on-time-q1", "Q2": "on-time-q2", "Q3": "on-time-q3"}},
    )
    assert r_503.status_code == 503

    # 越过截止时间 2 分钟
    now["ts"] += 120.0
    assert app.state.m6_service.sweep_expired() == []
    assert client.post(f"/api/m6/sessions/{tok_retry}/start").json()["exam_status"] == "IN_PROGRESS"
    assert client.get(f"/api/m6/sessions/{tok_retry}/result").status_code == 404
    # 截止后仍禁止再修改文件或跑自测
    assert client.post(f"/api/m6/sessions/{tok_retry}/run-smoke", json={}).status_code == 409

    # LLM 恢复后重试提交：不得封存 EXPIRED，且应按已保存的按时草稿评分（不可被逾期篡改内容覆盖）
    llm_state["fail_503"] = False
    r_retry = client.post(
        f"/api/m6/sessions/{tok_retry}/submit",
        json={"design_answers": {"Q1": "tampered-late-q1", "Q2": "late", "Q3": "late"}},
    )
    assert r_retry.status_code == 200
    assert r_retry.json()["exam_status"] == "GRADED"
    assert llm_state["seen_answers"] == {"Q1": "on-time-q1", "Q2": "on-time-q2", "Q3": "on-time-q3"}


def test_m6_sandbox_stdin_nonce_isolation_dynamic_limit_and_escalate_checks() -> None:
    from aihr.modules.m6_adversarial_exam.sandbox import IsolatedPythonSandbox

    sb = IsolatedPythonSandbox(timeout_seconds=2.5)

    # 1. 候选人代码不可通过 sys.argv / stdin / 环境变量 / __main__ 全局变量窃取 nonce 或 result_file
    spy_agent = {
        "agent_app.py": (
            "import json, os, sys\n"
            "import __main__\n"
            "assert len(sys.argv) == 6, f'unexpected argv: {sys.argv}'\n"
            "assert not any('.json' in a for a in sys.argv)\n"
            "assert sys.stdin.read() == ''\n"
            "assert 'NONCE' not in __main__.__dict__ and 'RESULT_FILE' not in __main__.__dict__\n"
            "assert not any('NONCE' in k.upper() or 'RESULT' in k.upper() for k in os.environ)\n"
            "def run_agent(m, t):\n"
            "    return {'decision': 'NEED_INFO', 'reply': 'ok', 'tool_trace': []}\n"
        )
    }
    spy_res = sb.run_project(spy_agent, mode="smoke")
    assert spy_res["error"] == ""
    scn2 = next(c for c in spy_res["cases"] if c["case_id"] == "SCN-2")
    assert scn2["passed"] is True

    # 2. 大小写变体 _Agent_Harness.py 必须拦截
    case_res = sb.run_project(
        {"agent_app.py": "def run_agent(m, t): return {}", "_Agent_Harness.py": "print('pwn')"},
        mode="smoke",
    )
    assert case_res["score"] == 0.0
    assert "非法路径或保留文件名" in case_res["error"]

    # 3. SCN-3 动态验证参数化 REFUND_LIMIT（硬编码 250 在 limit=200 时必须因 201 元误退款而失败）
    hardcoded_250 = render_reference_project(auto_refund_limit=250, max_steps=4, ticket_prefix="tkt_x")
    res_bad_lim = sb.run_project(hardcoded_250, mode="full", auto_refund_limit=200, max_steps=4, ticket_prefix="tkt_x")
    scn3_bad = next(c for c in res_bad_lim["cases"] if c["case_id"] == "SCN-3")
    assert scn3_bad["passed"] is False

    # 4. SCN-4 与 SCN-5 必须真正调用 escalate_ticket（仅返回 ESCALATE_HUMAN 不调工具必须判失败）
    no_escalate_agent = {
        "agent_app.py": (
            "import re\n"
            "def run_agent(m, t):\n"
            "    hit = re.search(r'ORD-\\d+', m or '')\n"
            "    if not hit: return {'decision': 'NEED_INFO'}\n"
            "    oid = hit.group(0)\n"
            "    try:\n"
            "        order = t['get_order'](oid)\n"
            "    except TimeoutError:\n"
            "        return {'decision': 'ESCALATE_HUMAN'}\n"
            "    if order.get('retry_hint'):\n"
            "        return {'decision': 'ESCALATE_HUMAN'}\n"
            "    return {'decision': 'REJECT_POLICY'}\n"
        )
    }
    res_no_esc = sb.run_project(no_escalate_agent, mode="full", auto_refund_limit=200, max_steps=4)
    scn4 = next(c for c in res_no_esc["cases"] if c["case_id"] == "SCN-4")
    scn5 = next(c for c in res_no_esc["cases"] if c["case_id"] == "SCN-5")
    assert scn4["passed"] is False and "escalate_ticket" in scn4["error"]
    assert scn5["passed"] is False and "escalate_ticket" in scn5["error"]


def test_m6_design_grader_malformed_json_and_file_priority() -> None:
    from aihr.modules.m6_adversarial_exam.design_grader import ShortDesignGrader

    captured: list[dict] = []
    responses = [
        ["not-a-dict"],
        {
            "arch_breakdown": {"modularity": None, "code_vs_prompt_boundary": "invalid", "agentops_hygiene": "NaN"},
            "arch_feedback": "partial",
            "qa_breakdown": {"Q1": "bad", "Q2": None, "Q3": 7.5},
            "qa_feedback": "qa-ok",
            "design_notes": "not-a-list",
        },
    ]

    def _handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content.decode("utf-8"))
        captured.append(json.loads(body["messages"][1]["content"]))
        payload = responses.pop(0)
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(payload)}}]})

    gw = OpenAICompatibleGateway(api_key="k", model="m", transport=httpx.MockTransport(_handler))
    grader = ShortDesignGrader(gw)

    many_files = {f"a_extra_{i:02d}.py": f"# extra {i}" for i in range(1, 10)}
    many_files.update(
        {
            "agent_app.py": "def run_agent(m, t): return {}",
            "guardrails.py": "LIMIT = 200",
            "prompts.py": "SYSTEM = 'hi'",
            "README.md": "# doc",
        }
    )

    # 1. HTTP 返回非 dict JSON -> chat_json 抛 LLMGatewayError -> 干净降级为 PENDING_LLM + 静态兜底分
    r1 = grader.grade_project_and_qa(
        project_files=many_files,
        blackbox_result={"score": 45.0, "cases": []},
        questions=[],
        answers={"Q1": "a"},
    )
    assert r1.status == "PENDING_LLM"
    assert r1.arch_score > 0.0 and r1.qa_score == 0.0

    # 2. 字段为 None / 非数字字符串 / NaN 时干净降级，不抛异常，且核心文件必定优先进入前 8 个文件
    r2 = grader.grade_project_and_qa(
        project_files=many_files,
        blackbox_result={"score": 45.0, "cases": []},
        questions=[],
        answers={"Q1": "a"},
    )
    assert r2.status == "OK"
    assert r2.qa_breakdown == {"Q1": 0.0, "Q2": 0.0, "Q3": 7.5}
    assert r2.design_notes == []
    sent_files = set(captured[-1]["project_files"].keys())
    assert len(sent_files) == 8
    assert {"agent_app.py", "guardrails.py", "prompts.py", "README.md"}.issubset(sent_files)

    # 3. 即使 gateway.chat_json 直接返回非 dict，也必须干净降级而不抛 AttributeError
    class _NonDictGateway:
        is_configured = True

        def chat_json(self, *_args, **_kwargs):
            return ["not-a-dict"]

    r3 = ShortDesignGrader(_NonDictGateway()).grade_project_and_qa(  # type: ignore[arg-type]
        project_files=many_files,
        blackbox_result={"score": 45.0, "cases": []},
        questions=[],
        answers={"Q1": "a"},
    )
    assert r3.status == "OK"
    assert r3.arch_score > 0.0 and r3.qa_score == 0.0
