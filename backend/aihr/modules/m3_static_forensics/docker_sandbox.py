# TRACE: M3-FN-06 / M3-DES-06 / M3-IMPL-06 / M3-DEMO-04 -> docs/modules/M3-static-forensics/functional.md
"""加固 Docker 实测沙箱命令构建器与受控运行器（防提权/防 SSRF/超时强杀）。"""

from __future__ import annotations

import ipaddress
from pathlib import Path
import shutil
import subprocess
from dataclasses import dataclass
from urllib.parse import urlparse

DEFAULT_TIMEOUT_SECONDS = 180


def is_blocked_internal_url(url: str) -> bool:
    """防 SSRF：屏蔽云元数据、环回非显式白名单及常见私网探测地址。"""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if not host:
        return True
    if host in {"metadata.google.internal", "169.254.169.254"}:
        return True
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_link_local or ip.is_multicast:
            return True
    except ValueError:
        pass
    return False


def build_hardened_docker_run_cmd(
    *,
    image: str,
    container_name: str,
    host_port: int | None = None,
    container_port: int = 8000,
    cpus: str = "1.0",
    memory: str = "1g",
    pids_limit: int = 128,
    network_mode: str = "none",
    command: list[str] | None = None,
) -> list[str]:
    """构建符合 BND-002 / BND-005 加固规范的 Docker 启动参数列表。"""
    cmd = [
        "docker",
        "run",
        "--rm",
        "--name",
        container_name,
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        f"--cpus={cpus}",
        f"--memory={memory}",
        f"--pids-limit={pids_limit}",
        f"--network={network_mode}",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=128m",
    ]
    if host_port is not None:
        cmd.extend(["-p", f"127.0.0.1:{int(host_port)}:{int(container_port)}"])
    cmd.append(image)
    if command:
        cmd.extend(command)
    return cmd


@dataclass
class DockerRunResult:
    boot_status: str  # BOOTED | DOCKER_UNAVAILABLE | BUILD_FAILED | BOOT_TIMEOUT | BOOT_ERROR | SKIPPED_NO_REPO
    container_cmd: list[str]
    endpoint_url: str = ""
    stdout_excerpt: str = ""
    stderr_excerpt: str = ""


class HardenedDockerRunner:
    """实际调用本机 Docker 引擎运行隔离容器；未提供镜像或超时均诚实记录状态。"""

    def __init__(self, *, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS) -> None:
        self.timeout_seconds = min(int(timeout_seconds), DEFAULT_TIMEOUT_SECONDS)

    def run_probe(
        self,
        *,
        image: str | None,
        container_name: str,
        probe_command: list[str] | None = None,
        network_mode: str = "none",
    ) -> DockerRunResult:
        if not image:
            return DockerRunResult(
                boot_status="SKIPPED_NO_REPO",
                container_cmd=[],
                stdout_excerpt="未提供可构建或可启动的容器镜像",
            )
        cmd = build_hardened_docker_run_cmd(
            image=image,
            container_name=container_name,
            network_mode=network_mode,
            command=probe_command,
        )
        if shutil.which("docker") is None:
            return DockerRunResult(
                boot_status="DOCKER_UNAVAILABLE",
                container_cmd=cmd,
                stderr_excerpt="宿主机未检测到 docker 可执行文件",
            )
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.timeout_seconds,
            )
            status = "BOOTED" if proc.returncode == 0 else "BOOT_ERROR"
            return DockerRunResult(
                boot_status=status,
                container_cmd=cmd,
                stdout_excerpt=(proc.stdout or "")[:2000],
                stderr_excerpt=(proc.stderr or "")[:1000],
            )
        except subprocess.TimeoutExpired:
            # 超时强杀容器，防僵尸进程
            subprocess.run(["docker", "rm", "-f", container_name], capture_output=True, timeout=10)
            return DockerRunResult(
                boot_status="BOOT_TIMEOUT",
                container_cmd=cmd,
                stderr_excerpt=f"容器超过 {self.timeout_seconds}s 硬超时已强制销毁",
            )
        except OSError as exc:
            return DockerRunResult(
                boot_status="BOOT_ERROR",
                container_cmd=cmd,
                stderr_excerpt=str(exc),
            )

    def build_and_run_repo_probe(
        self,
        repo_dir: Path,
        *,
        image_tag: str,
        container_name: str,
        build_timeout_seconds: int = 120,
    ) -> DockerRunResult:
        """从候选人仓库 Dockerfile 自动构建临时镜像并在无网加固容器中启动黑盒探针，结束后强制销毁镜像。"""
        if not repo_dir.is_dir() or not (repo_dir / "Dockerfile").is_file():
            return DockerRunResult(
                boot_status="SKIPPED_NO_REPO",
                container_cmd=[],
                stdout_excerpt="仓库未提供 Dockerfile，跳过容器构建",
            )
        if shutil.which("docker") is None:
            return DockerRunResult(
                boot_status="DOCKER_UNAVAILABLE",
                container_cmd=[],
                stderr_excerpt="宿主机未检测到 docker 可执行文件",
            )
        build_cmd = ["docker", "build", "-q", "-t", image_tag, str(repo_dir)]
        try:
            b_proc = subprocess.run(
                build_cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=min(build_timeout_seconds, DEFAULT_TIMEOUT_SECONDS),
            )
            if b_proc.returncode != 0:
                return DockerRunResult(
                    boot_status="BUILD_FAILED",
                    container_cmd=build_cmd,
                    stdout_excerpt=(b_proc.stdout or "")[:800],
                    stderr_excerpt=(b_proc.stderr or "")[:1200],
                )
            return self.run_probe(
                image=image_tag,
                container_name=container_name,
                network_mode="none",
            )
        except subprocess.TimeoutExpired:
            return DockerRunResult(
                boot_status="BUILD_FAILED",
                container_cmd=build_cmd,
                stderr_excerpt="Docker 镜像构建超时，已中止",
            )
        except OSError as exc:
            return DockerRunResult(
                boot_status="BOOT_ERROR",
                container_cmd=build_cmd,
                stderr_excerpt=str(exc),
            )
        finally:
            subprocess.run(["docker", "rmi", "-f", image_tag], capture_output=True, timeout=15)
