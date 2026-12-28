# TRACE: M2-FN-01 / M2-DES-01 / M2-IMPL-01 / M2-DEMO-01 -> docs/modules/M2-ingestion-redaction/functional.md
"""安全 ZIP 批量解包（防 zip-slip/炸弹/GBK 中文乱码）与可插拔只读邮箱采集协议。"""

from __future__ import annotations

import io
import zipfile
from pathlib import PurePosixPath
from typing import Protocol


class UnsafeArchiveError(ValueError):
    """ZIP 解包安全拦截异常（路径穿越、超量文件、超大小炸弹或损坏压缩包）。"""


class ImapReadonlyAdapterProtocol(Protocol):
    """预留企业 HR 只读邮箱采集接口（首期仅留协议，不直连真实邮箱）。"""

    def fetch_unread_attachments(self, *, limit: int = 20) -> list[tuple[str, bytes]]: ...


_ALLOWED_EXTENSIONS = {".pdf", ".docx", ".md", ".txt", ".html", ".htm"}


def _decode_zip_filename(info: zipfile.ZipInfo) -> str:
    raw_name = info.filename
    # 若未置 UTF-8 标志位且含非 ASCII 字节，按 CP437 还原再以 GBK/UTF-8 解码
    if not (info.flag_bits & 0x800):
        try:
            raw_bytes = raw_name.encode("cp437")
            try:
                return raw_bytes.decode("utf-8")
            except UnicodeDecodeError:
                return raw_bytes.decode("gbk", errors="replace")
        except UnicodeEncodeError:
            return raw_name
    return raw_name


def _sanitize_member_name(name: str) -> str:
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or (len(normalized) >= 2 and normalized[1] == ":"):
        raise UnsafeArchiveError(f"ZIP 成员包含绝对路径，已安全拦截：{name}")
    parts = [p for p in PurePosixPath(normalized).parts if p not in ("", ".")]
    if any(p == ".." for p in parts):
        raise UnsafeArchiveError(f"ZIP 成员包含目录穿越路径，已安全拦截：{name}")
    return "/".join(parts)


def unpack_safe_zip(
    zip_bytes: bytes,
    max_files: int = 50,
    max_total_bytes: int = 50_000_000,
) -> list[tuple[str, bytes]]:
    """安全解压简历压缩包，拦截路径穿越、超额文件与解压炸弹。"""
    results: list[tuple[str, bytes]] = []
    total_size = 0
    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes), mode="r")
    except zipfile.BadZipFile as exc:
        raise UnsafeArchiveError(f"压缩包损坏或格式非法：{exc}") from exc

    with zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            decoded_name = _decode_zip_filename(info)
            safe_name = _sanitize_member_name(decoded_name)
            parts = PurePosixPath(safe_name).parts
            base_name = PurePosixPath(safe_name).name
            if base_name.startswith(".") or "__MACOSX" in parts:
                continue
            ext = PurePosixPath(base_name).suffix.lower()
            if ext not in _ALLOWED_EXTENSIONS:
                continue
            if len(results) >= max_files:
                raise UnsafeArchiveError(f"ZIP 文件数量超过上限 {max_files}")
            if info.file_size > max_total_bytes or total_size + info.file_size > max_total_bytes:
                raise UnsafeArchiveError(f"ZIP 解压总大小超过上限 {max_total_bytes} 字节")
            data = zf.read(info)
            total_size += len(data)
            if total_size > max_total_bytes:
                raise UnsafeArchiveError(f"ZIP 实际解压大小超过上限 {max_total_bytes} 字节")
            results.append((base_name, data))
    return results
