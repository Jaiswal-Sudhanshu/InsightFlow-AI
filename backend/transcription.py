import os
import time
from urllib.parse import quote

import httpx

TRANSCRIPT_URL = "https://api.supadata.ai/v1/transcript"


class TranscriptionError(RuntimeError):
    pass


def transcribe_video(url: str) -> list[tuple[str, int]]:
    key = os.getenv("SUPADATA_API_KEY")
    if not key:
        return []
    if not os.getenv("OPENAI_API_KEY"):
        raise TranscriptionError("Set OPENAI_API_KEY before starting automatic transcription and analysis.")

    deadline = time.monotonic() + 110
    try:
        with httpx.Client(headers={"x-api-key": key}, follow_redirects=False) as client:
            response = client.get(
                TRANSCRIPT_URL,
                params={"url": url, "mode": "auto", "text": "false", "chunkSize": 550},
                timeout=105,
            )
            result = response.raise_for_status().json()
            if response.status_code == 202:
                job_id = quote(result["jobId"], safe="")
                while result.get("status") in {None, "queued", "active"}:
                    remaining = deadline - time.monotonic()
                    if remaining <= 2:
                        raise TranscriptionError("Automatic transcription took too long. Try a shorter video or add a transcript.")
                    time.sleep(2)
                    response = client.get(f"{TRANSCRIPT_URL}/{job_id}", timeout=min(10, remaining - 2))
                    result = response.raise_for_status().json()
                if result.get("status") != "completed":
                    raise TranscriptionError("The transcription service could not process this video.")
            content = result.get("content")
            if not isinstance(content, list):
                raise TranscriptionError("The transcription service returned an unexpected response.")
            return [(chunk["text"], max(0, int(chunk["offset"] / 1000))) for chunk in content]
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in {403, 404, 422}:
            raise TranscriptionError("Automatic transcription is unavailable for this video.") from exc
        raise TranscriptionError("The transcription service returned an error. Check its configuration and quota.") from exc
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        raise TranscriptionError("The transcription service did not return usable audio text.") from exc
