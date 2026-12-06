"""Bound untrusted ZIP/EPUB metadata and file reads before decompression."""
from pathlib import Path
import stat
from zipfile import ZipFile

MAX_ENTRIES = 50000
MAX_TOTAL_BYTES = 1024 * 1024 * 1024
MAX_MEMBER_BYTES = 64 * 1024 * 1024
MAX_TEXT_BYTES = 8 * 1024 * 1024
MAX_JSON_BYTES = 16 * 1024 * 1024


def validate_zip(archive: ZipFile) -> None:
    infos = archive.infolist()
    if not infos or len(infos) > MAX_ENTRIES:
        raise ValueError("Archive entry count outside safety limit")
    seen = set()
    total = 0
    for info in infos:
        raw_name = info.orig_filename
        name = raw_name.rstrip("/") if info.is_dir() else raw_name
        parts = name.split("/")
        if (not name or "\\" in name or any(p in ("", ".", "..") or ":" in p
                or any(ord(c) < 32 for c in p) for p in parts)):
            raise ValueError("Unsafe archive member path")
        key = name.casefold()
        if key in seen:
            raise ValueError("Duplicate or case-aliased archive member")
        seen.add(key)
        mode = (info.external_attr >> 16) & 0o170000
        if mode not in (0, stat.S_IFREG, stat.S_IFDIR):
            raise ValueError("Archive contains a link or special file")
        total += info.file_size
        if (info.file_size > MAX_MEMBER_BYTES or total > MAX_TOTAL_BYTES
                or info.flag_bits & 1):
            raise ValueError("Archive exceeds expansion limits or is encrypted")


def read_member(archive: ZipFile, name: str, limit=MAX_TEXT_BYTES) -> bytes:
    info = archive.getinfo(name)
    if info.file_size > limit:
        raise ValueError("Archive member exceeds size limit")
    with archive.open(info) as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Archive member exceeds size limit")
    return data


def require_file(path: Path, limit: int) -> Path:
    if path.is_symlink():
        raise ValueError("Linked archive file")
    if not path.is_file():
        raise FileNotFoundError("Missing archive file")
    if path.stat().st_size > limit:
        raise ValueError("Oversized archive file")
    return path
