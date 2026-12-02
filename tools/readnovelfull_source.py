#!/usr/bin/env python3
"""Strict, public-page ReadNovelFull adapter (no login or challenge bypass).

The public book page shows only a few chapters. The ordinary AJAX chapter
archive supplies the complete ordered URL catalogue. No chapter URL is guessed.
"""
from __future__ import annotations

from bs4 import BeautifulSoup
import re
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

HOST = "readnovelfull.com"
BOOK = re.compile(r"/([a-z0-9][a-z0-9_-]*)\.html\Z")
# The site has published numeric chapters using these literal typo-prefixes.
# Accept only exact, source-listed URLs with a numbered chapter, never guess slugs.
CHAPTER = re.compile(r"/([a-z0-9][a-z0-9_-]*)/(?:chapter|chapters|chatper|charter|c)-?([1-9][0-9]*)(?:[a-z_-][a-z0-9_-]*)?\.html\Z")
PROLOGUE = re.compile(r"/([a-z0-9][a-z0-9_-]*)/prologue\.html\Z")
# Source-confirmed, distinct editorial front matter. Preserve this exact link
# without conflating it with the novel's proper Chapter 1.
WORLD_DOMINATION_FRONT_MATTER = "/world-domination-system/c-1-power-levels-and-abbreviations.html"
# Exact source-listed final note observed in run 46957199547. It is a
# separate reading entry, never a substitute for a missing numbered chapter.
MODEL_WIZARD_BOOK = "https://readnovelfull.com/hogwarts-i-am-such-a-model-wizard.html"
MODEL_WIZARD_NOTE = "/hogwarts-i-am-such-a-model-wizard/note-original-authors-final-thoughts.html"
MODEL_WIZARD_NOTE_LABEL = "original-author-final-note"


MODEL_WIZARD_TRANSLATOR_NOTE = "/hogwarts-i-am-such-a-model-wizard/note-translators-final-thoughts.html"
MODEL_WIZARD_TRANSLATOR_LABEL = "translator-final-note"
# Ordered, source-observed end matter; these labels never count as numbered chapters.
MODEL_WIZARD_NOTES = {
    MODEL_WIZARD_NOTE: MODEL_WIZARD_NOTE_LABEL,
    MODEL_WIZARD_TRANSLATOR_NOTE: MODEL_WIZARD_TRANSLATOR_LABEL,
}
MODEL_WIZARD_NOTE_PATTERNS = {
    MODEL_WIZARD_NOTE_LABEL: r"\boriginal author\s*s?\s+final thoughts\b",
    MODEL_WIZARD_TRANSLATOR_LABEL: r"\btranslator\s*s?\s+final thoughts\b",
}


def _is_final_note_title(title: str, label: str) -> bool:
    words = re.sub(r"[^a-z0-9]+", " ", title.casefold()).strip()
    return bool(re.search(MODEL_WIZARD_NOTE_PATTERNS[label], words))

# The chapter archive explicitly labels these as Chapter 152 and Chapter 152-2.
# They are distinct reading entries, not two interchangeable URLs for one page.
PATH_TO_HEAVEN_SPLIT = (
    "https://readnovelfull.com/path-to-heaven/chapter-152-unique-spirit-root-physique.html",
    "https://readnovelfull.com/path-to-heaven/chapter-152-2-toying-with-me-on-purpose.html",
)

LEGEND_BOOK = "https://readnovelfull.com/legend-of-swordsman-v1.html"
LEGEND_TYPO_5247 = "/legend-of-swordsman/chapter-chhapter-5247-5247-a-suitable-treasure.html"
LEGEND_CANONICAL_5247 = "https://readnovelfull.com/legend-of-swordsman/chapter-5247-a-suitable-treasure.html"
LEGEND_REAL_5333 = "/legend-of-swordsman/home-chapter-5333.html"

ARCHIVE = "/ajax/chapter-archive"
MAX_HTML = 12 * 1024 * 1024
MAX_CHAPTERS = 20000
MIN_CHAPTER_CHARS = 200
LOCK_MARKERS = ("unlock this chapter", "purchase this chapter", "subscribe to unlock",
                "this chapter is locked", "verify you are human")
BODY_SELECTORS = ("#chr-content", ".chr-c")


class SourceError(ValueError):
    """Invalid source URL, chapter catalogue, or inaccessible public content."""


def _parts(value: str):
    try:
        p = urlsplit(value)
        port = p.port
    except ValueError as exc:
        raise SourceError("Malformed ReadNovelFull URL") from exc
    if (p.scheme != "https" or p.hostname not in (HOST, "www." + HOST)
            or port is not None or p.username or p.password or p.fragment):
        raise SourceError("Only public HTTPS readnovelfull.com URLs are supported")
    return p


def validate_book_url(url: str) -> str:
    p = _parts(url)
    if p.query or not BOOK.fullmatch(p.path):
        raise SourceError("Expected https://readnovelfull.com/book-slug.html")
    return "https://" + HOST + p.path


def validate_chapter_url(url: str, *, book_prefix: str = "") -> tuple[str, int, str]:
    p = _parts(url)
    numbered = CHAPTER.fullmatch(p.path)
    prologue = PROLOGUE.fullmatch(p.path)
    is_known_front_matter = p.path == WORLD_DOMINATION_FRONT_MATTER
    is_legend_5333 = p.path == LEGEND_REAL_5333
    is_final_note = p.path in MODEL_WIZARD_NOTES
    if p.query or (numbered is None and prologue is None
                   and not is_known_front_matter and not is_legend_5333 and not is_final_note):
        raise SourceError("Invalid ReadNovelFull chapter URL")
    prefix = (numbered.group(1) if numbered else
              prologue.group(1) if prologue else
              "legend-of-swordsman" if is_legend_5333 else
              "hogwarts-i-am-such-a-model-wizard" if is_final_note else "world-domination-system")
    if book_prefix and prefix != book_prefix:
        raise SourceError("Chapter link belongs to another novel")
    chapter_number = (-1 if is_final_note else 5333 if is_legend_5333 else
                      0 if is_known_front_matter or prologue else int(numbered.group(2)))
    return ("https://" + HOST + p.path, chapter_number, prefix)


def archive_url(novel_id: str) -> str:
    if not re.fullmatch(r"[1-9][0-9]{0,11}", str(novel_id)):
        raise SourceError("Invalid public novel identifier")
    return f"https://{HOST}{ARCHIVE}?novelId={novel_id}"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise SourceError("Unexpected redirect; no access workaround attempted")


def fetch_public_html(url: str) -> str:
    p = _parts(url)
    is_archive = p.path == ARCHIVE
    if is_archive:
        qs = parse_qs(p.query, strict_parsing=True)
        if set(qs) != {"novelId"} or len(qs["novelId"]) != 1:
            raise SourceError("Unexpected AJAX query parameters")
        archive_url(qs["novelId"][0])
    elif p.query or (not BOOK.fullmatch(p.path) and not CHAPTER.fullmatch(p.path)
                     and not PROLOGUE.fullmatch(p.path)
                     and p.path != WORLD_DOMINATION_FRONT_MATTER
                     and p.path != LEGEND_REAL_5333
                     and p.path not in MODEL_WIZARD_NOTES):
        raise SourceError("Refusing non-novel ReadNovelFull URL")
    headers = {"User-Agent": "NovelLibraryReadNovelFull/1.0", "Accept": "text/html"}
    if is_archive:
        headers["X-Requested-With"] = "XMLHttpRequest"
    try:
        with build_opener(NoRedirect()).open(Request(url, headers=headers),
                                               timeout=25) as res:
            if res.status != 200 or res.headers.get("cf-mitigated", "").lower() == "challenge":
                raise SourceError("Access challenge or unexpected HTTP response")
            if res.headers.get_content_type() not in ("text/html", "application/xhtml+xml"):
                raise SourceError("Source response was not HTML")
            raw = res.read(MAX_HTML + 1)
            if len(raw) > MAX_HTML:
                raise SourceError("ReadNovelFull HTML exceeds 12 MiB limit")
    except HTTPError as exc:
        raise SourceError(f"ReadNovelFull returned HTTP {exc.code}; stopped") from exc
    except URLError as exc:
        raise SourceError(f"ReadNovelFull not reachable: {exc.reason}") from exc
    html = raw.decode("utf-8-sig", errors="replace")
    title = BeautifulSoup(html, "html.parser").title
    if title and any(s in title.get_text(" ", strip=True).casefold()
                     for s in ("just a moment", "attention required", "access denied")):
        raise SourceError("Source access challenge; stopped")
    return html


def book_metadata(page: str, url: str) -> dict:
    url = validate_book_url(url)
    soup = BeautifulSoup(page, "html.parser")
    title_node = soup.select_one("h3.title, .book .title, h1.title, h1")
    title = title_node.get_text(" ", strip=True) if title_node else ""
    if not title or len(title) > 250:
        raise SourceError("Book title missing or implausible")
    id_node = soup.select_one("#rating[data-novel-id], [data-novel-id]")
    novel_id = id_node.get("data-novel-id", "") if id_node else ""
    archive_url(novel_id)
    author = "Unknown"
    for line in soup.select(".info-meta li"):
        raw = line.get_text(" ", strip=True)
        if raw.lower().startswith("author"):
            author = raw.split(":", 1)[-1].strip()[:240] or "Unknown"
            break
    # Select by priority, not DOM order: .desc is an earlier book-title panel.
    description_node = next((soup.select_one(selector) for selector in
                             (".desc-text", "#tab-description", "[itemprop='description']")
                             if soup.select_one(selector)), None)
    description = description_node.get_text(" ", strip=True) if description_node else ""
    genres: list[str] = []
    status = ""
    for line in soup.select(".info-meta li"):
        raw = line.get_text(" ", strip=True)
        if raw.lower().startswith("genre"):
            genres = [a.get_text(" ", strip=True) for a in line.select("a")][:30]
        elif raw.lower().startswith("status"):
            value = raw.split(":", 1)[-1].strip().casefold()
            if "complet" in value:
                status = "Completed"
            elif "ongoing" in value:
                status = "Ongoing"
    return {
        "title": title, "author": author,
        "description": description[:16000], "genres": genres, "status": status,
        "source_url": url, "novel_id": novel_id,
    }


# Exact exceptional printed identities from the 27 Nov 2026 public
# catalogue and navigation audit. A missing printed Chapter 282 is not
# invented or silently counted as complete.
HOLLYWOOD_BOOK = "https://readnovelfull.com/im-in-hollywood-v1.html"
HOLLYWOOD_EXCEPTION_URLS = {
    "10.1": "/im-in-hollywood/chapter-101.html",
    "10.2": "/im-in-hollywood/chapter-102.html",
    "124 part1": "/im-in-hollywood/chapter-124-part1.html",
    "124.5 part2": "/im-in-hollywood/chapter-1245-part2.html",
    "129 part1": "/im-in-hollywood/chapter-129-part1.html",
    "129 part2": "/im-in-hollywood/chapter-129-part2.html",
    "129 part3": "/im-in-hollywood/chapter-129-part3.html",
    "130 part1": "/im-in-hollywood/chapter-130-part1.html",
    "130 part2": "/im-in-hollywood/chapter-130-part2.html",
    "133 part1": "/im-in-hollywood/chapter-133-part1.html",
    "133 part2": "/im-in-hollywood/chapter-133-part2.html",
    "134 part1": "/im-in-hollywood/chapter-134-part1.html",
    "134 part2": "/im-in-hollywood/chapter-134-part2.html",
    "136 part1": "/im-in-hollywood/chapter-136-part1.html",
    "136 part2": "/im-in-hollywood/chapter-136-part2.html",
    "136 part3": "/im-in-hollywood/chapter-136-part3.html",
    "137 part1": "/im-in-hollywood/chapter-137-part1.html",
    "137 part2": "/im-in-hollywood/chapter-137-part2.html",
    "137 part3": "/im-in-hollywood/chapter-137-part3.html",
    "137 part4": "/im-in-hollywood/chapter-137-part4.html",
    "138 part1": "/im-in-hollywood/chapter-138-part1.html",
    "138 part2": "/im-in-hollywood/chapter-138-part2.html",
    "150 part1": "/im-in-hollywood/chapter-150-part1.html",
    "150 part2": "/im-in-hollywood/chapter-150-part2.html",
    "101": "/im-in-hollywood/chapter-101-2.html",
    "102": "/im-in-hollywood/chapter-102-2.html",
}
HOLLYWOOD_SPLIT_GROUPS = {
    10: ("10.1", "10.2"),
    124: ("124 part1", "124.5 part2"),
    129: ("129 part1", "129 part2", "129 part3"),
    130: ("130 part1", "130 part2"),
    133: ("133 part1", "133 part2"),
    134: ("134 part1", "134 part2"),
    136: ("136 part1", "136 part2", "136 part3"),
    137: ("137 part1", "137 part2", "137 part3", "137 part4"),
    138: ("138 part1", "138 part2"),
    150: ("150 part1", "150 part2"),
}
PRINTED_LABEL = re.compile(
    r"\bchapter\s+([1-9][0-9]*(?:\.[1-9][0-9]*)?)(?:\s+part\s*([1-9][0-9]*))?\b",
    re.I,
)
HOLLYWOOD_TITLE = re.compile(
    r"Chapter\s+([1-9][0-9]*(?:\.[1-9][0-9]*)?)(?:\s+part\s*([1-9][0-9]*))?(?:\s*[:\-]\s*.+)?",
    re.I,
)


def _printed_identity(match) -> str:
    return match.group(1) + (f" part{match.group(2)}" if match.group(2) else "")


def _hollywood_index(anchors, *, allow_verified_prefix=False) -> list[dict]:
    rows = []
    seen_urls = set()
    labels = []
    for a in anchors:
        href = a["href"]
        canonical, slug_number, _ = validate_chapter_url(
            urljoin("https://" + HOST + "/", href), book_prefix="im-in-hollywood")
        title = (a.get("title") or a.get_text(" ", strip=True)).strip()
        match = HOLLYWOOD_TITLE.fullmatch(title)
        if not match:
            raise SourceError(f"Unrecognised Hollywood printed label: {title!r}")
        label = _printed_identity(match)
        base = int(match.group(1).split(".")[0])
        if base > MAX_CHAPTERS:
            raise SourceError("Hollywood printed chapter number exceeds limit")
        if label in HOLLYWOOD_EXCEPTION_URLS:
            if urlsplit(canonical).path != HOLLYWOOD_EXCEPTION_URLS[label]:
                raise SourceError("Hollywood exceptional entry does not match its verified URL")
        elif label != str(base) or base != slug_number or base in HOLLYWOOD_SPLIT_GROUPS:
            raise SourceError(f"Unverified Hollywood chapter mapping: {label!r}, {href!r}")
        if canonical in seen_urls:
            raise SourceError("Repeated Hollywood chapter URL")
        seen_urls.add(canonical)
        labels.append(label)
        rows.append({"position": len(rows) + 1, "chapter_number": base,
                     "printed_label": label, "title": title, "url": canonical})
        if len(rows) > MAX_CHAPTERS:
            raise SourceError("Chapter archive exceeds 20,000-chapter limit")
    final_number = rows[-1]["chapter_number"] if rows else 0
    expected = [label for n in range(1, final_number + 1)
                for label in HOLLYWOOD_SPLIT_GROUPS.get(n, (str(n),))]
    if final_number < 102:
        raise SourceError("Hollywood catalogue unexpectedly truncated")
    if labels == expected:
        return rows
    if final_number > 282 and labels == [x for x in expected if x != "282"]:
        if allow_verified_prefix:
            # The source's navigation jumps directly 281 -> 283. Explicit
            # partial ranges may recover only the contiguous verified prefix.
            # A full plan must still fail, never publish a false completion.
            return rows[:labels.index("283")]
        raise SourceError("Hollywood catalogue missing printed Chapter 282; full archive blocked")
    raise SourceError("Hollywood printed catalogue is incomplete, duplicate or out of order")


# The public catalogue audit confirmed nine two-part chapters with
# matching printed numbers and explicit part suffixes. Only this source
# and these numbers may use the exceptional multipart interpretation.
BEAST_BOOK = "https://readnovelfull.com/beast-piercing-the-heavens-v1.html"
BEAST_SPLITS = {11, 14, 18, 23, 27, 29, 35, 39, 40}
PART_SUFFIX = re.compile(r"\(([1-9][0-9]*)\)\s*$")


def _beast_index(anchors) -> list[dict]:
    groups = {}
    seen_urls = set()
    for anchor in anchors:
        url, number, _ = validate_chapter_url(
            urljoin("https://" + HOST + "/", anchor["href"]),
            book_prefix="beast-piercing-the-heavens")
        title = (anchor.get("title") or anchor.get_text(" ", strip=True)).strip()
        printed = PRINTED_LABEL.match(title)
        if not printed or printed.group(1) != str(number) or printed.group(2):
            raise SourceError("Beast catalogue chapter label disagrees with URL")
        if url in seen_urls:
            raise SourceError("Repeated Beast chapter URL")
        seen_urls.add(url)
        part = PART_SUFFIX.search(title)
        if number in BEAST_SPLITS:
            if not part or part.group(1) not in ("1", "2") or not url.endswith("-" + part.group(1) + ".html"):
                raise SourceError("Unverified Beast chapter part identity")
            part_number = int(part.group(1))
        else:
            part_number = 0
        group = groups.setdefault(number, {})
        if part_number in group:
            raise SourceError("Conflicting Beast chapter identity")
        group[part_number] = {"chapter_number": number, "title": title, "url": url}
        if part_number:
            group[part_number]["printed_label"] = f"{number} part{part_number}"
        if len(seen_urls) > MAX_CHAPTERS or number > MAX_CHAPTERS:
            raise SourceError("Chapter archive exceeds limit")
    if max(groups, default=0) < 209 or sorted(groups) != list(range(1, max(groups) + 1)):
        raise SourceError("Beast catalogue is truncated or has missing chapters")
    rows = []
    for n, group in sorted(groups.items()):
        if set(group) != ({1, 2} if n in BEAST_SPLITS else {0}):
            raise SourceError("Beast catalogue missing a verified chapter part")
        for _, row in sorted(group.items()):
            rows.append({**row, "position": len(rows) + 1})
    return rows


def chapter_index(page: str, book_url: str, *, allow_verified_prefix=False) -> list[dict]:
    """Use the actual full AJAX chapter list, never invent slug or chapter URLs."""
    validate_book_url(book_url)
    soup = BeautifulSoup(page, "html.parser")
    anchors = soup.select("ul.list-chapter li a[href], .list-chapter li a[href]")
    if not anchors:
        raise SourceError("AJAX chapter archive did not contain a chapter list")
    if book_url == HOLLYWOOD_BOOK:
        return _hollywood_index(anchors, allow_verified_prefix=allow_verified_prefix)
    if book_url == BEAST_BOOK:
        return _beast_index(anchors)
    seen: dict[int, dict] = {}
    split_chapters: dict[int, dict] = {}
    chapter_prefix = ""
    skipped_legend_alias = False
    final_notes: dict[str, dict] = {}
    for anchor in anchors:
        href = anchor["href"]
        url = urljoin("https://" + HOST + "/", href)
        if book_url == LEGEND_BOOK and url == "https://" + HOST + LEGEND_TYPO_5247:
            if skipped_legend_alias:
                raise SourceError("Repeated publisher typo alias")
            skipped_legend_alias = True
            continue
        try:
            canonical, position, prefix = validate_chapter_url(
                url, book_prefix=chapter_prefix)
        except SourceError as exc:
            # Preserve the exact untrusted archive href for diagnosis. Do not
            # normalise, repair, or guess a replacement URL.
            raise SourceError(
                f"Invalid ReadNovelFull chapter link in {book_url}: "
                f"{href!r}: {exc}"
            ) from exc
        if not chapter_prefix:
            chapter_prefix = prefix
        title = anchor.get("title") or anchor.get_text(" ", strip=True)
        title = title.strip()[:240] or ("Prologue" if position == 0 else f"Chapter {position}")
        if position == -1:
            label = MODEL_WIZARD_NOTES[urlsplit(canonical).path]
            if (book_url != MODEL_WIZARD_BOOK or label in final_notes
                    or not _is_final_note_title(title, label)):
                raise SourceError("Unverified or duplicate Model Wizard final note")
            final_notes[label] = {"title": title, "url": canonical,
                                  "printed_label": label}
            continue
        if position in seen:
            if seen[position]["url"] == canonical:
                continue
            # An independently inspected public archive contains a genuine
            # named Chapter 152-2 immediately after Chapter 152. Retain both
            # original URL entries, without treating arbitrary duplicates
            # as legitimate split chapters.
            if (book_url == "https://readnovelfull.com/path-to-heaven-v1.html"
                    and position == 152
                    and seen[position]["url"] == PATH_TO_HEAVEN_SPLIT[0]
                    and canonical == PATH_TO_HEAVEN_SPLIT[1]
                    and "152-2" in title
                    and position not in split_chapters):
                split_chapters[position] = {
                    "position": position, "title": title, "url": canonical,
                }
                continue
            raise SourceError(
                f"Duplicate Chapter {position} links in archive for {book_url}: "
                f"{seen[position]['url']!r} and {canonical!r}"
            )
        seen[position] = {"position": position, "title": title, "url": canonical}
        if len(seen) + len(split_chapters) > MAX_CHAPTERS:
            raise SourceError("Chapter archive exceeds 20,000-chapter limit")
    if skipped_legend_alias and (
            seen.get(5247, {}).get("url") != LEGEND_CANONICAL_5247
            or seen.get(5333, {}).get("url") != "https://" + HOST + LEGEND_REAL_5333):
        raise SourceError("Legend archive missing verified canonical 5247 or real 5333")
    numbered = sorted(n for n in seen if n > 0)
    missing = ([n for n in range(1, numbered[-1] + 1) if n not in seen]
               if numbered else [])
    if not numbered or missing:
        example = ", ".join(str(n) for n in missing[:8])
        detail = (f"{len(missing)} missing numbered chapters, first: {example}"
                  if missing else "no numbered chapters")
        raise SourceError(f"Chapter archive is missing or misnumbering chapters: {detail}")
    # Position is the reading/EPUB order; chapter_number is the printed number.
    # Preserve a genuine prologue without renumbering the source's Chapter 1.
    ordered = ([seen[0]] if 0 in seen else []) + [
        row for n in numbered
        for row in ([seen[n]] + ([split_chapters[n]] if n in split_chapters else []))
    ]
    if final_notes:
        if len(ordered) + len(final_notes) > MAX_CHAPTERS:
            raise SourceError("Chapter archive exceeds 20,000-chapter limit")
        for label in MODEL_WIZARD_NOTES.values():
            if label in final_notes:
                ordered.append({**final_notes[label], "position": numbered[-1] + 1})
    for position, row in enumerate(ordered, 1):
        row["chapter_number"] = row["position"]
        row["position"] = position
    return ordered


def discover(book_url: str, *, fetcher=fetch_public_html, allow_verified_prefix=False) -> dict:
    book_url = validate_book_url(book_url)
    page = fetcher(book_url)
    metadata = book_metadata(page, book_url)
    rows = chapter_index(fetcher(archive_url(metadata["novel_id"])), book_url,
                         allow_verified_prefix=allow_verified_prefix)
    # The visible first chapters must agree with the AJAX archive to guard
    # against a valid but unrelated novelId in an altered book page.
    soup = BeautifulSoup(page, "html.parser")
    visible = {}
    for a in soup.select(".list-chapter a[href], #list-chapter a[href]"):
        try:
            canonical, number, _ = validate_chapter_url(urljoin(book_url, a["href"]))
        except SourceError:
            continue
        if number in (0, 1, 2):
            visible[number] = canonical
    by_number = {row["chapter_number"]: row["url"] for row in rows}
    for number, candidate in visible.items():
        if by_number.get(number) != candidate:
            raise SourceError("Book page and AJAX archive chapter links disagree")
    metadata["numChapters"] = len(rows)
    metadata["chapters"] = rows
    return metadata


def extract_chapter(page: str, *, number: int, title: str,
                    printed_label: str | None = None) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    page_title = soup.title.get_text(" ", strip=True).casefold() if soup.title else ""
    if any(x in page_title for x in ("just a moment", "attention required", "access denied")):
        raise SourceError("Access challenge returned instead of chapter")
    # A chapter page often has an h1 *book* title and an h2 chapter title.
    headings = [h.get_text(" ", strip=True) for h in
                soup.select(".chapter-title, h1, h2, h3")]
    heading = next((h for h in headings if re.search(
        r"\bchapter\s+([1-9][0-9]*)\b", h, re.I)), "")
    m = re.search(r"\bchapter\s+([1-9][0-9]*)\b", heading, re.I)
    is_prologue = any(re.search(r"\bprologue\b", h, re.I) for h in headings)
    is_known_front_matter = (
        "power levels and abbreviations" in title.casefold()
        and any("power levels and abbreviations" in h.casefold() for h in headings)
    )
    if number == 0 and not (is_prologue or is_known_front_matter):
        raise SourceError("Expected prologue heading or verified front-matter heading")
    if printed_label in MODEL_WIZARD_NOTE_PATTERNS:
        if (not _is_final_note_title(title, printed_label)
                or not any(_is_final_note_title(h, printed_label) for h in headings)):
            raise SourceError("Expected matching final thoughts heading")
    elif printed_label is not None:
        printed = PRINTED_LABEL.search(heading)
        identity = _printed_identity(printed) if printed else ""
        part = PART_SUFFIX.search(heading)
        if printed and part and not printed.group(2):
            identity = f"{printed.group(1)} part{part.group(1)}"
        if identity != printed_label:
            raise SourceError(f"Expected printed Chapter {printed_label}; received {heading!r}")
    if printed_label not in MODEL_WIZARD_NOTE_PATTERNS and m and int(m.group(1)) != number:
        raise SourceError(f"Expected Chapter {number}, received Chapter {m.group(1)}")
    node = next((soup.select_one(selector) for selector in BODY_SELECTORS
                 if soup.select_one(selector)), None)
    if node is None:
        raise SourceError("Recognised chapter text container not found")
    for unwanted in node.select(
        "script,style,iframe,nav,button,aside,form,"
        ".ads,.adv,.advertisement,[id*='advert'],[class*='advert']"
    ):
        unwanted.decompose()
    paragraphs = [x.get_text(" ", strip=True) for x in node.select("p")]
    text = "\n\n".join(filter(None, paragraphs)) if paragraphs else (
        "\n\n".join(x.strip() for x in node.stripped_strings if x.strip()))
    if any(marker in text.casefold() for marker in LOCK_MARKERS):
        raise SourceError("Chapter locked or access restricted; stopped")
    if len(text) < MIN_CHAPTER_CHARS:
        raise SourceError(f"Chapter {number} has only {len(text)} text characters")
    return {"title": title, "text": text}
