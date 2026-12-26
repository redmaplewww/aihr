# TRACE: M6-FN-02 / M6-DES-02 / M6-IMPL-02 / M6-DEMO-02 -> docs/modules/M6-adversarial-exam/functional.md
"""净空环境变量的隔离子进程沙箱（python -I -B，单测硬超时强杀进程树）。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

# 2 条公开自测（20 分）+ 4 条隐藏单测（40 分），满分 60 分
_HARNESS_TEMPLATE = r"""
import json, sys, traceback
sys.path.insert(0, sys.argv[1])
import solution

MODE = sys.argv[2]
MAX_RETRIES = int(sys.argv[3])
PREFIX = sys.argv[4]

def run_case(fn):
    try:
        fn()
        return {"passed": True, "error": ""}
    except Exception as exc:
        return {"passed": False, "error": f"{type(exc).__name__}: {exc}"}

def pub_1():
    r = solution.AgentToolRunner(max_retries=MAX_RETRIES)
    res = r.execute(solution.ToolRequest("ticket", {"a": 1}, f"{PREFIX}_p1"), lambda n, p: {"id": 42})
    assert res["status"] == "ok", f"expected ok got {res}"
    assert res["attempts"] == 1, f"expected 1 attempt got {res['attempts']}"
    assert res["cached"] is False, f"expected cached=False got {res}"

def pub_2():
    calls = {"n": 0}
    def flaky(n, p):
        calls["n"] += 1
        if calls["n"] == 1:
            raise solution.TransientToolError("503 busy")
        return {"ok": True}
    r = solution.AgentToolRunner(max_retries=MAX_RETRIES)
    res = r.execute(solution.ToolRequest("mail", {"x": 1}, f"{PREFIX}_p2"), flaky)
    assert res["status"] == "ok", f"expected ok got {res}"
    assert res["attempts"] == 2 and calls["n"] == 2, f"expected 2 attempts got {res}, calls={calls['n']}"

def hid_1():
    calls = {"n": 0}
    def once(n, p):
        calls["n"] += 1
        return {"seq": calls["n"]}
    r = solution.AgentToolRunner(max_retries=MAX_RETRIES)
    req = solution.ToolRequest("notify", {"k": 1}, f"{PREFIX}_h1")
    r1 = r.execute(req, once)
    r2 = r.execute(req, once)
    assert calls["n"] == 1, f"duplicate invoke detected: {calls['n']}"
    assert r1["status"] == "ok" and r2["status"] == "ok"
    assert r2["cached"] is True and r2["result"] == r1["result"], f"cache mismatch: {r2}"

def hid_2():
    calls = {"n": 0}
    def always_503(n, p):
        calls["n"] += 1
        raise solution.TransientToolError("503 always")
    r = solution.AgentToolRunner(max_retries=MAX_RETRIES)
    res = r.execute(solution.ToolRequest("search", {}, f"{PREFIX}_h2"), always_503)
    assert calls["n"] == 1 + MAX_RETRIES, f"expected {1+MAX_RETRIES} calls got {calls['n']}"
    assert res["status"] == "error", f"expected error got {res}"

def hid_3():
    calls = {"n": 0}
    def bad_arg(n, p):
        calls["n"] += 1
        raise ValueError("invalid param")
    r = solution.AgentToolRunner(max_retries=MAX_RETRIES)
    res = r.execute(solution.ToolRequest("calc", {}, f"{PREFIX}_h3"), bad_arg)
    assert calls["n"] == 1, f"ValueError must not retry, got {calls['n']}"
    assert res["status"] == "error", f"expected error got {res}"

def hid_4():
    calls = {"n": 0}
    def timeout_then_ok(n, p):
        calls["n"] += 1
        if calls["n"] == 1:
            raise TimeoutError("timed out")
        return {"recovered": True}
    r = solution.AgentToolRunner(max_retries=MAX_RETRIES)
    req = solution.ToolRequest("webhook", {}, f"{PREFIX}_h4")
    r1 = r.execute(req, timeout_then_ok)
    assert r1["status"] == "error", f"TimeoutError must return error, got {r1}"
    r2 = r.execute(req, timeout_then_ok)
    assert calls["n"] == 2 and r2["status"] == "ok" and r2["cached"] is False, f"failed call must not be cached: {r2}"

cases = [
    ("PUB-1", "正常首次调用", 10, pub_1),
    ("PUB-2", "临时故障 1 次后成功", 10, pub_2),
]
if MODE == "full":
    cases.extend([
        ("HID-1", "同 idempotency_key 幂等防重复", 12, hid_1),
        ("HID-2", "临时故障持续超过上限有界停止", 10, hid_2),
        ("HID-3", "参数错误 ValueError 快速失败", 8, hid_3),
        ("HID-4", "超时异常标 error 且不污染缓存", 10, hid_4),
    ])

out = []
for cid, title, pts, fn in cases:
    r = run_case(fn)
    out.append({"case_id": cid, "title": title, "max_score": pts, "score": pts if r["passed"] else 0, **r})
print(json.dumps(out, ensure_ascii=False))
"""


def _build_sanitized_env() -> dict[str, str]:
    """彻底剥离所有 AIHR_* / API KEY / SMTP 敏感变量，仅保留最小系统运行变量。"""
    allow = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATHEXT"}
    return {k: v for k, v in os.environ.items() if k.upper() in allow}


class IsolatedPythonSandbox:
    """隔离运行候选人提交的 Python 代码，支持公开自测与全量评分。"""

    def __init__(self, *, timeout_seconds: float = 2.0) -> None:
        self.timeout_seconds = timeout_seconds

    def run(
        self,
        code: str,
        *,
        mode: str = "smoke",
        max_retries: int = 2,
        idempotency_prefix: str = "req_demo",
    ) -> dict[str, Any]:
        with tempfile.TemporaryDirectory(prefix="aihr_exam_") as tmp:
            sol_file = Path(tmp) / "solution.py"
            harness_file = Path(tmp) / "_harness.py"
            sol_file.write_text(code or "", encoding="utf-8")
            harness_file.write_text(_HARNESS_TEMPLATE, encoding="utf-8")

            try:
                proc = subprocess.run(
                    [sys.executable, "-I", "-B", str(harness_file), tmp, mode, str(max_retries), idempotency_prefix],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=_build_sanitized_env(),
                    timeout=self.timeout_seconds,
                    cwd=tmp,
                )
            except subprocess.TimeoutExpired:
                return {
                    "timed_out": True,
                    "score": 0.0,
                    "max_score": 20.0 if mode == "smoke" else 60.0,
                    "cases": [],
                    "error": f"代码执行超过 {self.timeout_seconds}s 硬超时（疑似死循环/未限次重试），已强制终止进程",
                }
            except OSError as exc:
                return {
                    "timed_out": False,
                    "score": 0.0,
                    "max_score": 20.0 if mode == "smoke" else 60.0,
                    "cases": [],
                    "error": f"沙箱启动异常：{exc}",
                }

            if proc.returncode != 0:
                return {
                    "timed_out": False,
                    "score": 0.0,
                    "max_score": 20.0 if mode == "smoke" else 60.0,
                    "cases": [],
                    "error": (proc.stderr or proc.stdout or "运行出错")[:800],
                }

            try:
                cases = json.loads((proc.stdout or "").strip().splitlines()[-1])
            except Exception as exc:
                return {
                    "timed_out": False,
                    "score": 0.0,
                    "max_score": 20.0 if mode == "smoke" else 60.0,
                    "cases": [],
                    "error": f"无法解析测试输出：{exc}",
                }

            total_score = float(sum(c["score"] for c in cases))
            max_score = float(sum(c["max_score"] for c in cases))
            return {
                "timed_out": False,
                "score": total_score,
                "max_score": max_score,
                "cases": cases,
                "error": "",
            }
