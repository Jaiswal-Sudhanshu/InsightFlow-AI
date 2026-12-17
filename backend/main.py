import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import OpenAIError
from pydantic import BaseModel, Field

from analysis_graph import AnalysisError, create_graph
from sources import SourceError, load_source
from transcription import TranscriptionError

load_dotenv()
app = FastAPI(title="InsightFlow AI")
graph = create_graph()


class AnalysisRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)
    source_text: str | None = Field(default=None, max_length=200_000)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analysis")
def analyze(request: AnalysisRequest):
    try:
        source = load_source(request.url.strip(), request.source_text)
        if not source.segments:
            return {
                "status": "preview",
                "title": source.title,
                "source_url": source.url,
            }
        if not os.getenv("OPENAI_API_KEY"):
            raise HTTPException(503, "Set OPENAI_API_KEY in the backend environment to run an analysis.")
        return graph.invoke({"source": source})["report"]
    except (SourceError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except TranscriptionError as exc:
        raise HTTPException(502, str(exc)) from exc
    except AnalysisError as exc:
        raise HTTPException(502, str(exc)) from exc
    except OpenAIError as exc:
        raise HTTPException(502, "The AI provider could not complete this analysis. Check the backend credentials and model.") from exc
