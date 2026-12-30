# TRACE: M3-FN-04 / M3-DES-04 / M3-IMPL-04 -> docs/modules/M3-static-forensics/functional.md
"""多仓库精选、安全浅克隆（支持本地镜像与远端 HTTPS）、零 PII git log 演化取证与依赖提取器。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
from typing import Any
from urllib.parse import urlparse

import httpx

from .docker_sandbox import is_blocked_internal_url

_EMAIL_SCRUB_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_PHONE_SCRUB_RE = re.compile(r"(?<!\d)(?:\+?86[-\s]?)?1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}(?!\d)")
_SECRET_TOKEN_SCRUB_RE = re.compile(r"\b(?:sk-[A-Za-z0-9_\-]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b")
_PKG_NAME_RE = re.compile(r"^\s*([A-Za-z0-9_.\-]+)")
_FIX_TEST_RE = re.compile(r"(fix|bug|test|pytest|retry|timeout|refactor|idempoten|修复|单测|重试|幂等|容错|回滚)", re.IGNORECASE)
_SYNTHETIC_OWNERS = {"example", "demo", "org", "placeholder"}


@dataclass
class LocalRepoSnapshot:
    repo_url: str
    local_path: Path | None = None
    upstream_local_path: Path | None = None
    upstream_repo_url: str = ""
    clone_status: str = "LOCAL_PROVIDED"
    is_fork_hint: bool = False
    is_toy_hint: bool = False
    dockerfile_present: bool = False
    file_count: int = 0
    total_loc: int = 0
    commit_count: int = 0
    readme_text: str = ""
    top_files: list[str] = field(default_factory=list)
    dependency_packages: list[str] = field(default_factory=list)
    git_forensics: dict[str, Any] = field(default_factory=dict)


def safe_rmtree(target: Path | None) -> None:
    """兼容 Windows `.git/objects` 只读文件属性的安全临时目录清理。"""
    if target is None or not target.exists():
        return

    def _onerror(func: Any, path_str: str, _exc_info: Any) -> None:
        try:
            os.chmod(path_str, stat.S_IWRITE)
            func(path_str)
        except OSError:
            pass

    shutil.rmtree(target, onerror=_onerror)


def select_representative_repos(repo_urls: list[str], *, max_repos: int = 3) -> list[str]:
    """从盲评提取的仓库链接中去重精选最具代表性的 Top 2~3 个（跳过纯个人主页）。"""
    selected: list[str] = []
    seen: set[str] = set()
    for raw in repo_urls:
        url = raw.strip().rstrip("/").rstrip(".,;)")
        if url.lower().endswith(".git"):
            url = url[:-4]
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


def parse_owner_repo(repo_url: str) -> tuple[str, str, str]:
    """解析 (host, owner, repo_name)，失败返回空三元组。"""
    cleaned = (repo_url or "").strip().rstrip("/").rstrip(".,;)")
    if cleaned.lower().endswith(".git"):
        cleaned = cleaned[:-4]
    parsed = urlparse(cleaned)
    host = (parsed.hostname or "").lower()
    segs = [s for s in (parsed.path or "").split("/") if s]
    if not host or len(segs) < 2:
        return "", "", ""
    return host, segs[0], segs[1]


def scrub_forensic_excerpt(text: str) -> str:
    """脱敏仓库摘要/Diff/提交信息中的邮箱、手机号与疑似明文密钥（严守 BND-002）。"""
    txt = _EMAIL_SCRUB_RE.sub("[email]", text or "")
    txt = _PHONE_SCRUB_RE.sub("[phone]", txt)
    txt = _SECRET_TOKEN_SCRUB_RE.sub("[REDACTED_SECRET_KEY]", txt)
    return txt


def _scrub_pii_from_subject(subject: str) -> str:
    return scrub_forensic_excerpt(subject).strip()[:120]


def extract_git_log_forensics(local_path: Path, *, total_loc: int = 0) -> dict[str, Any]:
    """提取客观 Git 提交演化统计（严格遵守 BND-002：作者身份哈希匿名化，零姓名/零邮箱入账）。"""
    if not local_path.is_dir() or not (local_path / ".git").exists():
        return {
            "has_git_history": False,
            "commit_count": 0,
            "unique_author_count": 0,
            "dominant_author_ratio": 0.0,
            "active_days": 0,
            "first_commit_date": "",
            "last_commit_date": "",
            "span_days": 0,
            "fix_or_test_commits": 0,
            "bulk_dump_suspected": False,
            "multi_author_upstream_trace": False,
            "sample_commit_subjects": [],
        }

    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "PYTHONUTF8": "1"}
    try:
        proc = subprocess.run(
            ["git", "-C", str(local_path), "log", "-n", "200", "--format=%H|%at|%an<%ae>|%s"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            env=env,
        )
    except (OSError, subprocess.SubprocessError):
        return {"has_git_history": False, "commit_count": 0}

    if proc.returncode != 0 or not (proc.stdout or "").strip():
        return {"has_git_history": False, "commit_count": 0}

    author_counter: Counter[str] = Counter()
    timestamps: list[int] = []
    day_set: set[str] = set()
    subjects: list[str] = []
    fix_or_test_cnt = 0

    for raw_ln in (proc.stdout or "").splitlines():
        parts = raw_ln.split("|", 3)
        if len(parts) < 4:
            continue
        _sha, ts_str, raw_author, subj = parts
        anon_author = hashlib.sha256(raw_author.strip().lower().encode("utf-8")).hexdigest()[:8]
        author_counter[anon_author] += 1
        try:
            ts = int(ts_str.strip())
            timestamps.append(ts)
            dt_str = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
            day_set.add(dt_str)
        except ValueError:
            pass
        clean_subj = _scrub_pii_from_subject(subj)
        if clean_subj:
            if len(subjects) < 10:
                subjects.append(clean_subj)
            if _FIX_TEST_RE.search(clean_subj):
                fix_or_test_cnt += 1

    commit_count = sum(author_counter.values())
    if commit_count == 0:
        return {"has_git_history": False, "commit_count": 0}

    top_author_commits = author_counter.most_common(1)[0][1]
    dom_ratio = round(top_author_commits / commit_count, 3)
    unique_authors = len(author_counter)

    first_date = ""
    last_date = ""
    span_days = 0
    if timestamps:
        min_ts, max_ts = min(timestamps), max(timestamps)
        first_date = datetime.fromtimestamp(min_ts, tz=timezone.utc).strftime("%Y-%m-%d")
        last_date = datetime.fromtimestamp(max_ts, tz=timezone.utc).strftime("%Y-%m-%d")
        span_days = max(0, int((max_ts - min_ts) // 86400))

    bulk_dump = bool(commit_count <= 2 and total_loc >= 400)
    multi_author_upstream = bool(unique_authors >= 3 and dom_ratio < 0.65)

    return {
        "has_git_history": True,
        "commit_count": commit_count,
        "unique_author_count": unique_authors,
        "dominant_author_ratio": dom_ratio,
        "active_days": len(day_set),
        "first_commit_date": first_date,
        "last_commit_date": last_date,
        "span_days": span_days,
        "fix_or_test_commits": fix_or_test_cnt,
        "bulk_dump_suspected": bulk_dump,
        "multi_author_upstream_trace": multi_author_upstream,
        "sample_commit_subjects": subjects,
    }


def extract_dependency_packages(local_path: Path, *, max_pkgs: int = 30) -> list[str]:
    """从 requirements.txt / pyproject.toml / package.json 提取客观依赖包名列表。"""
    pkgs: list[str] = []
    if not local_path.is_dir():
        return pkgs

    req_file = local_path / "requirements.txt"
    if req_file.is_file():
        try:
            for ln in req_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = ln.strip()
                if not s or s.startswith("#") or s.startswith("-"):
                    continue
                m = _PKG_NAME_RE.match(s)
                if m:
                    name = m.group(1).lower()
                    if name not in pkgs:
                        pkgs.append(name)
        except OSError:
            pass

    pyproj = local_path / "pyproject.toml"
    if pyproj.is_file():
        try:
            txt = pyproj.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(r'["\']([A-Za-z0-9_.\-]{2,40})\s*(?:[><=~!]|["\'])', txt):
                cand = m.group(1).lower()
                if cand not in {"python", "version", "name", "description", "utf-8"} and cand not in pkgs:
                    pkgs.append(cand)
        except OSError:
            pass

    pkg_json = local_path / "package.json"
    if pkg_json.is_file():
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8", errors="ignore"))
            if isinstance(data, dict):
                for sec in ("dependencies", "devDependencies"):
                    sec_map = data.get(sec)
                    if isinstance(sec_map, dict):
                        for k in sec_map:
                            kl = str(k).lower()
                            if kl not in pkgs:
                                pkgs.append(kl)
        except (OSError, ValueError):
            pass

    return pkgs[:max_pkgs]


def inspect_local_repo_facts(
    local_path: Path,
    *,
    repo_url: str = "",
    upstream_local_path: Path | None = None,
    upstream_repo_url: str = "",
    clone_status: str = "LOCAL_PROVIDED",
) -> LocalRepoSnapshot:
    """只做客观文件树、依赖与零 PII Git 演进采样（绝不做正则语义打分）。"""
    ignore_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
    files: list[str] = []
    total_loc = 0
    readme_text = ""
    dockerfile_present = False

    if local_path.is_dir():
        for p in sorted(local_path.rglob("*")):
            if any(part in ignore_dirs for part in p.parts):
                continue
            if not p.is_file():
                continue
            rel = str(p.relative_to(local_path)).replace("\\", "/")
            files.append(rel)
            if p.name.lower() == "dockerfile":
                dockerfile_present = True
            if p.suffix.lower() in {".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".md", ".yaml", ".yml", ".toml", ".json"}:
                try:
                    content = p.read_text(encoding="utf-8", errors="ignore")
                    total_loc += len(content.splitlines())
                    if rel.lower() in {"readme.md", "readme.txt"} and not readme_text:
                        readme_text = scrub_forensic_excerpt(content[:4500])
                except OSError:
                    pass

    git_info = extract_git_log_forensics(local_path, total_loc=total_loc)
    git_info["clone_status"] = clone_status
    deps = extract_dependency_packages(local_path)
    commit_cnt = int(git_info.get("commit_count", 0))

    return LocalRepoSnapshot(
        repo_url=repo_url or str(local_path),
        local_path=local_path,
        upstream_local_path=upstream_local_path,
        upstream_repo_url=upstream_repo_url,
        clone_status=clone_status,
        is_fork_hint=upstream_local_path is not None or bool(upstream_repo_url) or bool(git_info.get("multi_author_upstream_trace")),
        is_toy_hint=(0 < len(files) <= 25 and total_loc <= 1500),
        dockerfile_present=dockerfile_present,
        file_count=len(files),
        total_loc=total_loc,
        commit_count=commit_cnt,
        readme_text=readme_text,
        top_files=files[:60],
        dependency_packages=deps,
        git_forensics=git_info,
    )


def _read_mirror_upstream_hint(mirror_path: Path) -> str:
    hint_file = mirror_path / ".aihr_upstream_url"
    if hint_file.is_file():
        try:
            return hint_file.read_text(encoding="utf-8", errors="ignore").strip()
        except OSError:
            pass
    try:
        proc = subprocess.run(
            ["git", "-C", str(mirror_path), "config", "--get", "aihr.upstream"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=4,
        )
        if proc.returncode == 0 and (proc.stdout or "").strip():
            return proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


def _probe_github_fork_parent(owner: str, repo: str) -> str:
    """轻量查询 GitHub 公开元数据，若是 Fork 仓则提取上游 parent.html_url / clone_url。"""
    api_url = f"https://api.github.com/repos/{owner}/{repo}"
    try:
        resp = httpx.get(
            api_url,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "AIHR-Forensics/2.0"},
            timeout=3.5,
        )
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, dict) and data.get("fork") and isinstance(data.get("parent"), dict):
                parent_url = str(data["parent"].get("html_url") or data["parent"].get("clone_url") or "").strip()
                if parent_url.lower().endswith(".git"):
                    parent_url = parent_url[:-4]
                return parent_url
    except Exception:
        pass
    return ""


def clone_repo_to_workspace(
    repo_url: str,
    dest_dir: Path,
    *,
    repo_mirror_root: Path | None = None,
    enable_remote_clone: bool = True,
) -> tuple[Path | None, str, str]:
    """将候选人仓库或上游开源库安全克隆至临时隔离目录；返回 (本地目录, clone_status, 检测到的上游URL)。"""
    host, owner, repo = parse_owner_repo(repo_url)
    if not host or not owner or not repo:
        return None, "UNREACHABLE_OR_UNCLONED", ""
    if is_blocked_internal_url(repo_url):
        return None, "BLOCKED_SSRF_URL", ""

    env = {
        **os.environ,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_ASKPASS": "",
        "GIT_HTTP_LOW_SPEED_LIMIT": "1000",
        "GIT_HTTP_LOW_SPEED_TIME": "6",
    }

    # 1. 优先检查隔离镜像目录（支持无外网沙箱攻防测试与内网 Git 镜像）
    if repo_mirror_root is not None and repo_mirror_root.is_dir():
        candidates = [
            repo_mirror_root / owner / repo,
            repo_mirror_root / owner / f"{repo}.git",
            repo_mirror_root / f"{owner}__{repo}",
            repo_mirror_root / f"{owner}__{repo}.git",
            repo_mirror_root / repo,
            repo_mirror_root / f"{repo}.git",
        ]
        for src in candidates:
            if not src.exists():
                continue
            upstream_hint = _read_mirror_upstream_hint(src)
            safe_rmtree(dest_dir)
            is_git_repo = (src / ".git").exists() or ((src / "HEAD").is_file() and (src / "objects").is_dir())
            if is_git_repo:
                try:
                    proc = subprocess.run(
                        ["git", "clone", "--no-hardlinks", "--", str(src), str(dest_dir)],
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=15,
                        env=env,
                    )
                    if proc.returncode == 0 and dest_dir.is_dir():
                        return dest_dir, "CLONED_MIRROR", upstream_hint
                except (OSError, subprocess.SubprocessError):
                    pass
            if src.is_dir():
                shutil.copytree(
                    src,
                    dest_dir,
                    ignore=shutil.ignore_patterns(".aihr_upstream_url"),
                    dirs_exist_ok=True,
                )
                return dest_dir, "CLONED_MIRROR", upstream_hint

    # 2. 公网受控浅克隆（跳过测试占位域名）
    if not enable_remote_clone or owner.lower() in _SYNTHETIC_OWNERS:
        return None, "UNREACHABLE_OR_UNCLONED", ""

    upstream_parent = _probe_github_fork_parent(owner, repo) if host == "github.com" else ""
    safe_rmtree(dest_dir)
    clone_target = repo_url.strip()
    try:
        proc = subprocess.run(
            ["git", "clone", "--depth", "50", "--no-tags", "--", clone_target, str(dest_dir)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=18,
            env=env,
        )
        if proc.returncode == 0 and dest_dir.is_dir():
            return dest_dir, "CLONED_REMOTE", upstream_parent
    except (OSError, subprocess.SubprocessError):
        pass

    safe_rmtree(dest_dir)
    return None, "UNREACHABLE_OR_UNCLONED", upstream_parent
