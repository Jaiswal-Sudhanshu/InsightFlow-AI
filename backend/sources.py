import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit

import httpx
from bs4 import BeautifulSoup

from transcription import transcribe_video
from youtube import download_captions

MAX_SOURCE_CHARS = 30_000
MAX_SEGMENTS = 600
CUE = re.compile(r"^\[?((?:\d{1,3}:)?\d{1,2}:[0-5]\d)\]?(?:\s+|$)")
VIDEO_ID = re.compile(r"[\w-]{11}", re.ASCII)
SUBSTACK = re.compile(r"[a-z0-9][a-z0-9-]{0,62}\.substack\.com")
POST = re.compile(r"/p/[a-zA-Z0-9][a-zA-Z0-9_-]{0,199}/?")


class SourceError(ValueError):
    pass


@dataclass(frozen=True)
class Segment:
    id: int
    text: str
    seconds: int | None = None


@dataclass(frozen=True)
class Source:
    title: str
    url: str
    segments: list[Segment]
    truncated: bool


def identify(url: str) -> tuple[str, str]:
    try:
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.username or parsed.password or parsed.port:
            raise SourceError("Enter an HTTPS YouTube or Substack post URL.")
    except ValueError as exc:
        raise SourceError("Enter a valid HTTPS YouTube or Substack post URL.") from exc

    host = parsed.hostname or ""
    video = ""
    if host == "youtu.be":
        video = parsed.path.strip("/")
    elif host in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
        if parsed.path == "/watch":
            video = parse_qs(parsed.query, max_num_fields=50).get("v", [""])[0]
        elif parsed.path.startswith(("/live/", "/shorts/")):
            video = parsed.path.split("/", 2)[2].rstrip("/")
    if VIDEO_ID.fullmatch(video):
        return "youtube", f"https://www.youtube.com/watch?v={video}"
    if SUBSTACK.fullmatch(host) and POST.fullmatch(parsed.path):
        return "substack", f"https://{host}{parsed.path.rstrip('/')}"
    raise SourceError("Use a YouTube video link or a publication.substack.com/p/… link.")


def segment_rows(rows: list[tuple[str, int | None]]) -> tuple[list[Segment], bool]:
    segments = []
    remaining = MAX_SOURCE_CHARS
    for raw, seconds in rows:
        text = " ".join(raw.split())
        while text:
            if remaining <= 0 or len(segments) >= MAX_SEGMENTS:
                return segments, True
            limit = min(1300, remaining)
            cut = text.rfind(" ", 0, limit + 1) if len(text) > limit else len(text)
            if cut <= 0:
                cut = limit
            segments.append(Segment(len(segments) + 1, text[:cut], seconds))
            remaining -= cut
            text = text[cut:].lstrip()
    return segments, False


def transcript_rows(transcript: str) -> list[tuple[str, int | None]]:
    rows = []
    seconds = None
    for line in transcript.splitlines():
        line = line.strip()
        match = CUE.match(line)
        if match:
            seconds = 0
            for part in match[1].split(":"):
                seconds = seconds * 60 + int(part)
            line = line[match.end():]
        if line:
            rows.append((line, seconds))
    return rows


def read_article(url: str) -> tuple[str, list[tuple[str, None]]]:
    try:
        with httpx.Client(timeout=12, follow_redirects=False, trust_env=False) as client:
            with client.stream("GET", url, headers={"Accept": "text/html"}) as response:
                if not response.is_success or "text/html" not in response.headers.get("content-type", ""):
                    raise SourceError("This post could not be fetched. Paste article text you can access.")
                data = bytearray()
                for chunk in response.iter_bytes(65536):
                    data.extend(chunk)
                    if len(data) > 4_000_000:
                        raise SourceError("This page is too large to fetch. Paste the article text instead.")
    except httpx.HTTPError as exc:
        raise SourceError("This post could not be fetched. Paste article text you can access.") from exc

    soup = BeautifulSoup(bytes(data), "html.parser")
    article = soup.select_one(".available-content .body, article .body, article")
    if article is None:
        raise SourceError("No readable article body was found. Paste article text you can access.")
    for node in article.select("script, style, nav, footer, form, button, .subscribe-widget"):
        node.decompose()
    title = soup.select_one("h1")
    rows = [(node.get_text(" ", strip=True), None) for node in article.select("p, h2, h3, li")]
    return title.get_text(" ", strip=True)[:300] if title else "Substack article", rows


def load_source(url: str, source_text: str | None) -> Source:
    kind, url = identify(url)
    if kind == "youtube":
        video_id = url.split("=", 1)[1]
        rows = transcript_rows(source_text) if source_text and source_text.strip() else download_captions(video_id)
        title = "YouTube video"
        if not rows and not (source_text and source_text.strip()):
            rows = transcribe_video(url)
        if not rows and not (source_text and source_text.strip()):
            return Source(title, url, [], False)
    elif source_text and source_text.strip():
        title, rows = "Substack article", [(line, None) for line in source_text.splitlines()]
    else:
        title, rows = read_article(url)

    segments, truncated = segment_rows(rows)
    if sum(len(segment.text) for segment in segments) < 100:
        raise SourceError("At least 100 characters of readable source text are required.")
    return Source(title, url, segments, truncated)
