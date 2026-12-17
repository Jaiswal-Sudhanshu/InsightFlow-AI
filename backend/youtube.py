import os
import re
from html import unescape
from urllib.parse import quote

import httpx

CAPTIONS_URL = "https://youtube.googleapis.com/youtube/v3/captions"
TIMING = re.compile(r"^(\d{2,}):([0-5]\d):([0-5]\d)[,.]\d{3}\s+-->")


def caption_rows(content: str) -> list[tuple[str, int]]:
    rows = []
    for block in re.split(r"\n\s*\n", content.replace("\r\n", "\n").strip()):
        lines = block.splitlines()
        for index, line in enumerate(lines[:2]):
            timing = TIMING.match(line.strip())
            if timing:
                hours, minutes, seconds = map(int, timing.groups())
                text = unescape(re.sub(r"<[^>]+>", "", " ".join(lines[index + 1:])))
                if text.strip():
                    rows.append((text, hours * 3600 + minutes * 60 + seconds))
                break
    return rows


def download_captions(video_id: str) -> list[tuple[str, int]]:
    token = os.getenv("YOUTUBE_ACCESS_TOKEN")
    if not token:
        return []
    try:
        with httpx.Client(
            headers={"Authorization": f"Bearer {token}"},
            timeout=10,
            follow_redirects=False,
        ) as client:
            response = client.get(CAPTIONS_URL, params={"videoId": video_id, "part": "snippet"})
            tracks = [
                track for track in response.raise_for_status().json().get("items", [])
                if track.get("snippet", {}).get("status") == "serving"
                and not track.get("snippet", {}).get("isDraft")
            ]
            if not tracks:
                return []
            tracks.sort(key=lambda track: track["snippet"].get("trackKind") == "ASR")
            track_id = quote(tracks[0]["id"], safe="")
            data = bytearray()
            with client.stream("GET", f"{CAPTIONS_URL}/{track_id}", params={"tfmt": "srt"}) as captions:
                captions.raise_for_status()
                for chunk in captions.iter_bytes(65536):
                    data.extend(chunk)
                    if len(data) > 2_000_000:
                        return []
            return caption_rows(data.decode("utf-8-sig"))
    except (httpx.HTTPError, ValueError, KeyError):
        return []
