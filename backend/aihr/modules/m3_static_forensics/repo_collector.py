# TRACE: M3-FN-04 / M3-DES-04 / M3-IMPL-04 -> docs/modules/M3-static-forensics/functional.md
"""多仓库精选器（仅选最具代表性的 Top 2~3 个仓库，无仓标 NO_PUBLIC_REPO）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class LocalRepoSnapshot:
    repo_url: str
    local_path: Path | None = None
    upstream_local_path: Path | None = None
    upstream_repo_url: str = ""
    is_fork_hint: bool = False
    is_toy_hint: bool = False
    file_count: int = 0
    total_loc: int = 0
    commit_count: int = 0
    readme_text: str = ""
    top_files: list[str] = field(default_factory=list)


def select_representative_repos(repo_urls: list[str], *, max_repos: int = 3) -> list[str]:
    """从盲评提取的仓库链接中去重精选最具代表性的 Top 2~3 个（跳过纯个人主页）。"""
    selected: list[str] = []
    seen: set[str] = set()
    for raw in repo_urls:
        url = raw.strip().rstrip("/").rstrip(".,;)")
        if not url or url.lower() in seen:
            continue
        parts = url.split("/")
        if len(parts) < 5:
            continue
        seen.add(url.lower())
        selected.append(url)
        if len(selected) >= max_repos:
            break
    return selected


def inspect_local_repo_facts(local_path: Path, *, repo_url: str = "", upstream_local_path: Path | None = None, upstream_repo_url: str = "") -> LocalRepoSnapshot:
    """只做客观文件与 Git 统计采样（绝不做语义打分或正则替代研判）。"""
    ignore_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
    files: list[str] = []
    total_loc = 0
    readme_text = ""

    if local_path.is_dir():
        for p in sorted(local_path.rglob("*")):
            if any(part in ignore_dirs for part in p.parts):
                continue
            if not p.is_file():
                continue
            rel = str(p.relative_to(local_path)).replace("\\", "/")
            files.append(rel)
            if p.suffix.lower() in {".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".md", ".yaml", ".yml", ".toml", ".json"}:
                try:
                    content = p.read_text(encoding="utf-8", errors="ignore")
                    total_loc += len(content.splitlines())
                    if rel.lower() in {"readme.md", "readme.txt"} and not readme_text:
                        readme_text = content[:4000]
                except OSError:
                    pass

    return LocalRepoSnapshot(
        repo_url=repo_url or str(local_path),
        local_path=local_path,
        upstream_local_path=upstream_local_path,
        upstream_repo_url=upstream_repo_url,
        is_fork_hint=upstream_local_path is not None or bool(upstream_repo_url),
        is_toy_hint=(0 < len(files) <= 25 and total_loc <= 1500),
        file_count=len(files),
        total_loc=total_loc,
        readme_text=readme_text,
        top_files=files[:40],
    )
