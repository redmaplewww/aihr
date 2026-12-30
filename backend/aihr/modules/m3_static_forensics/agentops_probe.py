# TRACE: M3-FN-05 / M3-DES-05 / M3-IMPL-05 / M3-DEMO-03 -> docs/modules/M3-static-forensics/functional.md
"""轻量化 AgentOPS 分级体检（T0/T1 仅触发 5 项轻量检查，绝不拿企业级 RBAC/A2A 误扣个人项目）。"""

from __future__ import annotations

import re
from pathlib import Path

from aihr.kernel.envelopes import AgentOpsCheckResult

_SECRET_LEAK_RE = re.compile(r"(?:sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|api_key\s*=\s*['\"][^'\"]{12,}['\"])")


def classify_agentops_tier(file_count: int, total_loc: int, has_multi_service: bool = False) -> str:
    if has_multi_service or total_loc >= 15000 or file_count >= 120:
        return "T3"
    if total_loc >= 5000 or file_count >= 45:
        return "T2"
    if total_loc >= 400 or file_count >= 5:
        return "T1"
    return "T0"


def run_lightweight_agentops_probe(
    repo_dir: Path | None,
    *,
    file_count: int = 0,
    total_loc: int = 0,
    readme_text: str = "",
    has_runtime_boot_error: bool = False,
) -> AgentOpsCheckResult:
    """按项目真实规模分级触发必要检查；T0/T1 严格仅执行 5 项轻量检查。"""
    has_docker = False
    has_tests = False
    has_env_example = False
    has_secret_leak = False
    has_error_handling_code = False

    if repo_dir is not None and repo_dir.is_dir():
        all_files = [
            p for p in repo_dir.rglob("*")
            if p.is_file() and ".git" not in p.parts and "node_modules" not in p.parts
        ]
        file_count = file_count or len(all_files)
        rel_names = [str(p.relative_to(repo_dir)).replace("\\", "/").lower() for p in all_files]
        has_docker = any("dockerfile" in n or "docker-compose" in n for n in rel_names)
        has_tests = any("test" in n or "spec" in n for n in rel_names)
        has_env_example = any(".env.example" in n or "config" in n or "requirements.txt" in n or "pyproject.toml" in n or "package.json" in n for n in rel_names)

        computed_loc = 0
        for p in all_files[:80]:
            if p.suffix.lower() in {".py", ".ts", ".tsx", ".js", ".env", ".yaml", ".yml", ".md"}:
                try:
                    txt = p.read_text(encoding="utf-8", errors="ignore")
                    computed_loc += len(txt.splitlines())
                    if _SECRET_LEAK_RE.search(txt):
                        has_secret_leak = True
                    if "try:" in txt or "catch" in txt or "timeout" in txt.lower():
                        has_error_handling_code = True
                    if not readme_text and p.name.lower() == "readme.md":
                        readme_text = txt[:4000]
                except OSError:
                    pass
        total_loc = total_loc or computed_loc

    if (repo_dir is None or not repo_dir.is_dir()) and file_count <= 0 and not readme_text.strip():
        return AgentOpsCheckResult(
            tier="UNVERIFIED",
            triggered_checks=[],
            readme_vs_runtime_gaps=[],
            score=0.0,
        )

    tier = classify_agentops_tier(file_count, total_loc, has_multi_service=False)

    # T0/T1 严格只跑 5 项轻量卫生检查（绝不包含多租户 / RBAC / A2A / Prometheus 企业级扣分）
    checks: list[dict[str, object]] = [
        {
            "check_id": "OPS-01",
            "title": "零明文密钥硬编码",
            "passed": not has_secret_leak,
            "detail": "未发现明显明文密钥" if not has_secret_leak else "检测到疑似硬编码 API Key",
        },
        {
            "check_id": "OPS-02",
            "title": "依赖清单与启动说明",
            "passed": has_env_example or bool(readme_text.strip()),
            "detail": "存在依赖/配置说明" if (has_env_example or readme_text.strip()) else "缺少依赖声明或最小运行说明",
        },
        {
            "check_id": "OPS-03",
            "title": "基础异常与超时保护",
            "passed": has_error_handling_code,
            "detail": "代码包含异常/超时处理分支" if has_error_handling_code else "未见到明显的异常或超时兜底",
        },
        {
            "check_id": "OPS-04",
            "title": "最小可复现自测/容器化",
            "passed": has_tests or has_docker,
            "detail": "已提供测试或 Dockerfile" if (has_tests or has_docker) else "暂无自动化测试或容器启动文件（轻量项）",
        },
        {
            "check_id": "OPS-05",
            "title": "文档声明与实测一致性",
            "passed": not has_runtime_boot_error,
            "detail": "未发现运行与文档明显冲突" if not has_runtime_boot_error else "README 宣称开箱即用但实际运行启动失败",
        },
    ]

    # 高规模项目才追加可扩展检查（T2/T3）
    if tier in {"T2", "T3"}:
        checks.append(
            {
                "check_id": "OPS-06",
                "title": "容器隔离与部署编排",
                "passed": has_docker,
                "detail": "具备 Dockerfile / compose" if has_docker else "中大型项目建议补充容器编排",
            }
        )

    gaps: list[str] = []
    rl = readme_text.lower()
    if has_runtime_boot_error and ("一键启动" in readme_text or "docker" in rl or "quick start" in rl or "开箱即用" in readme_text):
        gaps.append("README 宣称一键启动/开箱即用，但实测启动失败")
    if "100% test" in rl or "完整单元测试" in readme_text or "unit test" in rl:
        if not has_tests:
            gaps.append("README 宣称具备完整测试，但仓库中未发现测试目录或测试文件")
    if has_secret_leak:
        gaps.append("仓库存在疑似明文密钥硬编码，与安全工程声明不符")

    passed_count = sum(1 for c in checks if c["passed"])
    score = round((passed_count / len(checks)) * 100.0, 1) if checks else 0.0
    return AgentOpsCheckResult(
        tier=tier,
        triggered_checks=checks,
        readme_vs_runtime_gaps=gaps,
        score=score,
    )
