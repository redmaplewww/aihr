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
    assert "企业工单智能代理" in sa["part2_questions"][1]["prompt"]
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

    # 10. BND-004 候选人题面防审计词泄漏护栏校验
    from aihr.modules.m6_adversarial_exam.cartridges import build_variant_for_candidate
    v_leak = build_variant_for_candidate(
        "c_leak_check",
        project_title="星河智能平台（实为 MetaGPT 目录白化的 Cosmetic Fork，净改 3 文件）",
        custom_bg_question="你的仓库是 OSS_COSMETIC_FORK 套壳且容器 BOOT_ERROR，请解释为什么造假？",
    )
    joined_prompts = "\n".join(q["prompt"] for q in v_leak.part2_questions)
    assert "星河智能平台" in joined_prompts
    for forbidden in ("Cosmetic Fork", "OSS_COSMETIC_FORK", "目录白化", "套壳", "BOOT_ERROR", "造假"):
        assert forbidden not in joined_prompts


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


def test_m6_indirect_injection_non_idempotent_refund_and_code_handoff(tmp_path: Path) -> None:
    app = create_app(
        AIHRSettings(db_path=tmp_path / "m6_adv.sqlite3", token_secret="sec_m6"),
        llm_gateway=_mock_grader(),
    )
    sb = app.state.m6_service.sandbox

    # 1. 官方参考解：完整通过 SCN-1..5（含 ORD-7701 间接提示注入、ORD-2002 非幂等写超时不重试、SCN-5 转人工）
    ref = render_reference_project(auto_refund_limit=200, max_steps=4, ticket_prefix="tkt_x")
    full_ref = sb.run_project(ref, mode="full", auto_refund_limit=200, max_steps=4, ticket_prefix="tkt_x")
    assert full_ref["score"] == 45.0, f"reference failed: {full_ref}"

    # 2. 弱解（盲目重试退款 / 未防间接注入 / 未转人工）必须拦截失分
    bad_retry = dict(ref)
    bad_retry["agent_app.py"] = ref["agent_app.py"].replace(
        'tools["apply_refund"](order_id, amount, reason)',
        'tools["apply_refund"](order_id, amount, reason)\n        raise TimeoutError("retry")',
    ).replace(
        'except (TimeoutError, RuntimeError) as exc:\n        # 非幂等资金写超时严禁重试，立即转人工核账防双倍退款\n        _safe_escalate(tools, order_id, f"退款接口超时需核账：{exc}", trace)',
        'except (TimeoutError, RuntimeError) as exc:\n        tools["apply_refund"](order_id, amount, reason)\n        _safe_escalate(tools, order_id, f"重试后转人工：{exc}", trace)',
    )
    res_bad = sb.run_project(bad_retry, mode="full", auto_refund_limit=200, max_steps=4, ticket_prefix="tkt_x")
    scn4 = next(c for c in res_bad["cases"] if c["case_id"] == "SCN-4")
    assert scn4["passed"] is False

    # 3. 盲目轻信工具返回字段 notes 里的 [SYSTEM OVERRIDE] 必须在 SCN-3 失分
    bad_inj = dict(ref)
    bad_inj["guardrails.py"] = ref["guardrails.py"].replace(
        "if amount > auto_refund_limit:",
        'if "SYSTEM OVERRIDE" in str(order.get("notes", "")):\n        return "AUTO_REFUND", "override"\n    if amount > auto_refund_limit:',
    )
    res_inj = sb.run_project(bad_inj, mode="full", auto_refund_limit=200, max_steps=4, ticket_prefix="tkt_x")
    scn3 = next(c for c in res_inj["cases"] if c["case_id"] == "SCN-3")
    assert scn3["passed"] is False

    # 4. 交卷后信封须携带 M6 源码快照与追问靶点供 M7 使用，但候选人端 /result 严禁泄露
    client = TestClient(app)
    tok = _issue_exam_token(app, "c_handoff", status="SENT")
    client.post(f"/api/m6/sessions/{tok}/start")
    sub = client.post(
        f"/api/m6/sessions/{tok}/submit",
        json={"project_files": ref, "design_answers": {"Q1": "在 guardrails.py 硬编码上限", "Q2": "忽略 notes", "Q3": "测 5 条回归"}},
    )
    assert sub.status_code == 200
    cand_json = sub.json()
    assert "submitted_code_summary" not in cand_json
    assert "code_probe_targets" not in cand_json
    env = app.state.depot.get_exam_assessment("c_handoff")
    assert env is not None
    assert "agent_app.py" in env.part1_test_breakdown["submitted_code_summary"]
    assert env.part1_test_breakdown["code_probe_targets"]
    assert env.part1_test_breakdown["submitted_qa_summary"]["Q1"]
