# TRACE: M3-FN-04 / M3-DES-04 / M3-IMPL-04 / M3-DEMO-03 -> docs/modules/M3-static-forensics/functional.md
"""上游开源库真实 git diff 剥离对比工具（仅提取客观净改动供 LLM 语义判定）。"""

from __future__ import annotations

import subprocess
from pathlib import Path

from aihr.kernel.envelopes import OriginalityTier, OssUpstreamDiff


def compute_real_git_diff(
    upstream_dir: Path,
    candidate_dir: Path,
    *,
    upstream_repo_url: str = "",
    max_diff_chars: int = 8000,
) -> tuple[OssUpstreamDiff, str]:
    """使用真实 `git diff --no-index` 剥离上游开源代码，返回 (结构化统计, 原始净 diff 片段)。"""
    try:
        stat_proc = subprocess.run(
            [
                "git",
                "diff",
                "--no-index",
                "--stat",
                "--",
                str(upstream_dir),
                str(candidate_dir),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        # git diff --no-index 在有差异时返回码为 1，完全一致返回 0
        stat_text = (stat_proc.stdout or "").strip()

        patch_proc = subprocess.run(
            [
                "git",
                "diff",
                "--no-index",
                "-U2",
                "--",
                str(upstream_dir),
                str(candidate_dir),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        patch_text = (patch_proc.stdout or "").strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return (
            OssUpstreamDiff(
                upstream_repo=upstream_repo_url or str(upstream_dir),
                net_changed_files=0,
                diff_summary=f"无法执行 git diff：{exc}",
                llm_contribution_assessment="",
            ),
            "",
        )

    # 过滤掉 .git 内部差异行
    filtered_stat_lines = [
        ln for ln in stat_text.splitlines() if ln.strip() and "/.git/" not in ln and "\\.git\\" not in ln
    ]
    # 最后一行通常是 "N files changed, ..."
    changed_files = 0
    for ln in filtered_stat_lines:
        if "file changed" in ln or "files changed" in ln:
            first_tok = ln.strip().split()[0]
            if first_tok.isdigit():
                changed_files = int(first_tok)
            break
    if changed_files == 0 and filtered_stat_lines:
        changed_files = max(0, sum(1 for ln in filtered_stat_lines if "|" in ln))

    summary_text = "\n".join(filtered_stat_lines[-12:]) if filtered_stat_lines else "与上游仓库完全一致，无实质净改动"
    # 剔除 diff 输出里包含的 .git 块
    cleaned_patch_lines: list[str] = []
    skip_git_block = False
    for ln in patch_text.splitlines():
        if ln.startswith("diff --git "):
            skip_git_block = ("/.git/" in ln) or ("\\.git\\" in ln)
        if not skip_git_block:
            cleaned_patch_lines.append(ln)
    cleaned_patch = "\n".join(cleaned_patch_lines)[:max_diff_chars]

    return (
        OssUpstreamDiff(
            upstream_repo=upstream_repo_url or str(upstream_dir),
            net_changed_files=changed_files,
            diff_summary=summary_text,
            llm_contribution_assessment="",
        ),
        cleaned_patch,
    )


def classify_originality_from_llm(
    raw_tier: str | None,
    *,
    has_repo: bool,
    is_toy_hint: bool = False,
) -> OriginalityTier:
    """将 LLM 返回的原创层级映射为冻结枚举（无仓严格返回 NO_PUBLIC_REPO）。"""
    if not has_repo:
        return OriginalityTier.NO_PUBLIC_REPO
    valid = {t.value for t in OriginalityTier}
    if raw_tier and raw_tier in valid:
        return OriginalityTier(raw_tier)
    return OriginalityTier.ORIGINAL_PERSONAL_TOY if is_toy_hint else OriginalityTier.ORIGINAL_FULL_PROJECT
