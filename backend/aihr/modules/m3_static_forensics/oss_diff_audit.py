# TRACE: M3-FN-04 / M3-DES-04 / M3-IMPL-04 / M3-DEMO-03 -> docs/modules/M3-static-forensics/functional.md
"""上游开源库真实 git diff 剥离对比工具（仅提取客观净改动供 LLM 语义判定）。"""

from __future__ import annotations

import subprocess
from pathlib import Path

from aihr.kernel.envelopes import OriginalityTier, OssUpstreamDiff
from .repo_collector import scrub_forensic_excerpt


def _is_git_internal_path(path_text: str) -> bool:
    norm = path_text.replace("\\", "/")
    return "/.git/" in norm or norm.startswith(".git/") or norm.endswith("/.git")


def compute_real_git_diff(
    upstream_dir: Path,
    candidate_dir: Path,
    *,
    upstream_repo_url: str = "",
    max_diff_chars: int = 8000,
) -> tuple[OssUpstreamDiff, str]:
    """使用真实 `git diff --no-index` 剥离上游开源代码（精确排除 `.git/` 内部对象文件），返回 (结构化统计, 原始净 diff 片段)。"""
    try:
        numstat_proc = subprocess.run(
            [
                "git",
                "-c",
                "core.quotepath=false",
                "diff",
                "--no-index",
                "--numstat",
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
        numstat_text = (numstat_proc.stdout or "").strip()

        patch_proc = subprocess.run(
            [
                "git",
                "-c",
                "core.quotepath=false",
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

    # 使用永不截断路径的 --numstat 精确剔除一切 .git 内部元数据差异
    file_entries: list[str] = []
    total_ins = 0
    total_del = 0
    up_prefix = str(upstream_dir).replace("\\", "/").rstrip("/") + "/"
    cand_prefix = str(candidate_dir).replace("\\", "/").rstrip("/") + "/"

    for ln in numstat_text.splitlines():
        parts = ln.split("\t")
        if len(parts) < 3:
            continue
        ins_s, del_s, raw_path = parts[0].strip(), parts[1].strip(), parts[2].strip()
        if _is_git_internal_path(raw_path):
            continue
        ins_n = int(ins_s) if ins_s.isdigit() else 0
        del_n = int(del_s) if del_s.isdigit() else 0
        total_ins += ins_n
        total_del += del_n
        disp_path = raw_path.replace("\\", "/")
        for pfx in (cand_prefix, up_prefix):
            if disp_path.startswith(pfx):
                disp_path = disp_path[len(pfx) :]
        file_entries.append(f"{disp_path} | +{ins_n} -{del_n}")

    changed_files = len(file_entries)
    if changed_files > 0:
        preview_lines = file_entries[:12]
        preview_lines.append(f"{changed_files} files changed, {total_ins} insertions(+), {total_del} deletions(-)")
        summary_text = "\n".join(preview_lines)
    else:
        summary_text = "与上游仓库完全一致，无实质净改动"

    # 剔除 diff 输出里包含的 .git 块
    cleaned_patch_lines: list[str] = []
    skip_git_block = False
    for ln in patch_text.splitlines():
        if ln.startswith("diff --git "):
            skip_git_block = _is_git_internal_path(ln)
        if not skip_git_block:
            cleaned_patch_lines.append(ln)
    cleaned_patch = scrub_forensic_excerpt("\n".join(cleaned_patch_lines)[:max_diff_chars])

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
