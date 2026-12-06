"""Exact FreeWebNovel title-only normalisation and generated EPUB inspection.

No network access. Scan every chapter (including the first three) because a
later chapter can be affected even when the opening sample is clean.
"""
from __future__ import annotations

from hashlib import sha256
from html import escape
import json
from pathlib import Path
import shutil
import tempfile
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile
from tools.archive_safety import validate_zip, require_file, MAX_TEXT_BYTES, MAX_JSON_BYTES

SUFFIX = " | Free Web Novel"
NCX = "{http://www.daisy.org/z3986/2005/ncx/}"
XHTML = "{http://www.w3.org/1999/xhtml}"


def clean_title(title: str) -> str:
    # Remove exact trailing occurrences only; preserve case, punctuation and
    # internal occurrences. Removing repeated suffixes makes this idempotent.
    while title.endswith(SUFFIX):
        title = title.removesuffix(SUFFIX)
    return title


def is_freewebnovel(url: str) -> bool:
    return urlsplit(url).hostname in {"freewebnovel.com", "www.freewebnovel.com"}


def normalise_row(row: dict, raw: bytes) -> tuple[dict, bytes]:
    """Validate original bytes before changing only the first TXT title line."""
    if sha256(raw).hexdigest() != row.get("sha256"):
        raise ValueError("FreeWebNovel chapter checksum mismatch")
    header, separator, body = raw.partition(b"\n")
    # Preserve either LF or CRLF, and every byte after the first line.
    ending = b"\r" if header.endswith(b"\r") else b""
    title = row["title"]
    if not separator or header.removesuffix(ending) != title.encode("utf-8"):
        raise ValueError("FreeWebNovel TXT header disagrees with manifest")
    cleaned = clean_title(title)
    if not cleaned:
        raise ValueError("FreeWebNovel chapter title would be empty")
    if cleaned == title:
        return dict(row), raw
    updated = cleaned.encode("utf-8") + ending + separator + body
    return {**row, "title": cleaned, "sha256": sha256(updated).hexdigest()}, updated


def _xml_member(archive: ZipFile, name: str):
    if archive.getinfo(name).file_size > 8 * 1024 * 1024:
        raise ValueError("Oversized FreeWebNovel EPUB member")
    return ET.fromstring(archive.read(name))


def audit_book(book: Path, rows: list[dict] | None = None) -> dict:
    """Audit generated output; classify malformed archives as validation failures."""
    try:
        return _audit_book(book, rows)
    except (BadZipFile, ET.ParseError, KeyError, TypeError, IndexError) as exc:
        raise ValueError("Invalid or unsupported FreeWebNovel archive layout") from exc


def _audit_book(book: Path, rows: list[dict] | None = None) -> dict:
    """Read-only audit of every generated chapter's four title surfaces.

    Strictly reject unknown EPUB layouts or inconsistent titles rather than
    guessing at chapter identities. No prose or title text is logged.
    """
    if rows is None:
        metadata = json.loads(require_file(book / "metadata.json", MAX_JSON_BYTES).read_text(encoding="utf-8"))
        if not is_freewebnovel(metadata["source_url"]):
            raise ValueError("Not a FreeWebNovel archive")
        rows = json.loads(require_file(book / "chapters.json", MAX_JSON_BYTES).read_text(encoding="utf-8"))
        if metadata["chapter_count"] != len(rows):
            raise ValueError("FreeWebNovel chapter count mismatch")
    if not rows:
        raise ValueError("Empty FreeWebNovel chapter manifest")
    positions = [row["position"] for row in rows]
    if any(type(position) is not int or position < 1 for position in positions):
        raise ValueError("Invalid FreeWebNovel chapter position")
    if positions != list(range(positions[0], positions[0] + len(rows))):
        raise ValueError("FreeWebNovel chapter order mismatch")
    if len({row["file"] for row in rows}) != len(rows):
        raise ValueError("Duplicate FreeWebNovel chapter file")
    affected = []
    with ZipFile(book / "source.epub") as archive:
        validate_zip(archive)
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Duplicate EPUB members")
        toc = _xml_member(archive, "OEBPS/toc.ncx")
        nav = toc.findall(f"{NCX}navMap/{NCX}navPoint")
        if len(nav) != len(rows):
            raise ValueError("FreeWebNovel EPUB TOC count mismatch")
        for i, (row, point) in enumerate(zip(rows, nav), 1):
            name = row["file"]
            if (Path(name).name != name or name in {"", ".", ".."}
                    or (book / name).is_symlink() or row["chapter_number"] != row["position"]):
                raise ValueError("Invalid FreeWebNovel chapter identity")
            title = row["title"]
            normalise_row(row, require_file(book / name, MAX_TEXT_BYTES).read_bytes())
            member = f"chap{i:06d}.xhtml"
            content = point.find(f"{NCX}content")
            if content is None or content.get("src") != member:
                raise ValueError("FreeWebNovel EPUB TOC chapter reference mismatch")
            page = _xml_member(archive, "OEBPS/" + member)
            heading = page.find(f"{XHTML}body/{XHTML}h3")
            if heading is None or heading.get("class") != "fff_chapter_title":
                raise ValueError("Unknown FreeWebNovel EPUB chapter heading")
            labels = (
                point.findtext(f"{NCX}navLabel/{NCX}text"),
                page.findtext(f"{XHTML}head/{XHTML}title"),
                heading.text,
            )
            if any(label != title for label in labels):
                raise ValueError("FreeWebNovel EPUB chapter title disagrees with manifest")
            if clean_title(title) != title:
                affected.append(i)
    return {"chapters": len(rows), "first_three_affected": sum(i <= 3 for i in affected),
            "affected_chapters": len(affected)}


def require_clean(book: Path, rows: list[dict]) -> None:
    if audit_book(book, rows)["affected_chapters"]:
        raise ValueError("FreeWebNovel chapter title suffix remains in generated output")


def _replace_once(data: bytes, before: bytes, after: bytes) -> bytes:
    if data.count(before) != 1:
        raise ValueError("Unrecognised generated EPUB title markup")
    return data.replace(before, after, 1)


def repair_generated_book(book: Path) -> dict:
    """Repair a verified generated book without rebuilding prose or metadata.

    Stage a copy, modify only verified TXT headers, hashes and exact EPUB title
    elements, re-audit, then swap the directory. On a failed swap restore the
    original; the staging path also retains the original if interrupted.
    """
    report = audit_book(book)
    if not report["affected_chapters"]:
        return report
    rows = json.loads((book / "chapters.json").read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp(prefix=".fwn-title-", dir=book.parent))
    staging = tmp / "corrected"
    backup = tmp / "original"
    try:
        shutil.copytree(book, staging)
        patches = {}
        updated_rows = []
        with ZipFile(book / "source.epub") as original:
            toc = original.read("OEBPS/toc.ncx")
            for i, row in enumerate(rows, 1):
                path = staging / row["file"]
                updated, raw = normalise_row(row, path.read_bytes())
                updated_rows.append(updated)
                if updated["title"] == row["title"]:
                    continue
                path.write_bytes(raw)
                old, new = (escape(x).encode("utf-8") for x in (row["title"], updated["title"]))
                # Include the exact navigation entry identity to avoid replacing
                # the same words in another title, document title or chapter prose.
                prefix = f'<navPoint id="nav{i}" playOrder="{i}"><navLabel><text>'.encode()
                tail = f'</text></navLabel><content src="chap{i:06d}.xhtml"/></navPoint>'.encode()
                toc = _replace_once(toc, prefix + old + tail, prefix + new + tail)
                member = f"OEBPS/chap{i:06d}.xhtml"
                data = original.read(member)
                data = _replace_once(data, b"<title>" + old + b"</title>",
                                     b"<title>" + new + b"</title>")
                tag = b'<h3 class="fff_chapter_title">'
                patches[member] = _replace_once(data, tag + old + b"</h3>",
                                                tag + new + b"</h3>")
            patches["OEBPS/toc.ncx"] = toc
            with ZipFile(staging / "source.epub", "w") as corrected:
                corrected.comment = original.comment
                for info in original.infolist():
                    corrected.writestr(info, patches[info.filename] if info.filename in patches
                                       else original.read(info))
        (staging / "chapters.json").write_text(
            json.dumps(updated_rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        require_clean(staging, updated_rows)
        book.rename(backup)
        try:
            staging.rename(book)
        except OSError:
            # If rollback itself fails, the original must remain recoverable.
            backup.rename(book)
            raise
        shutil.rmtree(backup)
    finally:
        if not backup.exists():
            shutil.rmtree(tmp)
    return report
