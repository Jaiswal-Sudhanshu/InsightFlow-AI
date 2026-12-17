# InsightFlow AI

A local MVP that turns YouTube transcripts and public Substack posts into an executive summary, key points, and discussions. Each finding links to a quote checked against the source. Timestamped transcripts yield links to the relevant moment in the video.

## Run locally

Requirements are Python 3.11+, Node.js 20.9+, and an OpenAI API key.

In one PowerShell terminal, from the project directory:

```powershell
cd backend
python -m venv .venv
Copy-Item .env.example .env
notepad .env
.\.venv\Scripts\python.exe -m pip install -r requirements-windows.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Set `OPENAI_API_KEY` in the copied file. `OPENAI_MODEL` defaults to `gpt-4.1-mini`. The backend sends source text to OpenAI for analysis.

In a second terminal:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open [the dashboard](http://localhost:3000). Paste a supported URL. For YouTube, paste the transcript with cues such as `12:34 Discussion text` or configure `YOUTUBE_ACCESS_TOKEN` in the backend. When captions are unavailable, a URL by itself opens a video preview. To generate findings, add a transcript or configure caption access. The optional OAuth token needs the `youtube.force-ssl` scope and permission to edit the video's captions. It is a short-lived credential for local use. [YouTube caption download documentation](https://developers.google.com/youtube/data/reference/rest/v3/captions/download)

For a public Substack post, use its `publication.substack.com/p/…` URL. Paste text you can access if the article fetch fails. The analyzer covers up to 30,000 normalized source characters or 600 segments per report.

## Run in Ubuntu or WSL

If Windows Application Control blocks native dependencies, install Linux builds of Python and Node inside Ubuntu. Start the backend from `backend/`:

```bash
python3 -m venv .venv
cp .env.example .env
# Edit .env to set OPENAI_API_KEY.
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

In another Ubuntu terminal, run `npm ci` and `npm run dev` from `frontend/`.

## Structure

- `frontend/` contains the Next.js dashboard and API proxy.
- `backend/sources.py` validates URLs, ingests source text and prepares numbered segments.
- `backend/youtube.py` retrieves authorized captions using the YouTube Data API.
- `backend/analysis_graph.py` runs structured extraction and checks that each evidence quote appears in its cited segment.
- `backend/main.py` serves the FastAPI endpoints.

The MVP has no accounts or saved report history. PostgreSQL, pgvector, authentication, and billing are future phases.

## Railway deployment

Deploy the repository root as one Railway service. Railway builds the root Dockerfile and sets the public HTTP port through `PORT`. The Next.js server calls FastAPI on the container loopback address. The service health check verifies both processes at `/api/health`.

The dashboard can launch without credentials. For analysis, set `OPENAI_API_KEY` as a Railway service variable. Enable access controls before attaching a billed model key to an Internet-facing instance.

For link-only YouTube analysis, set `SUPADATA_API_KEY` alongside `OPENAI_API_KEY` in the backend or Railway service variables. InsightFlow tries configured YouTube captions first, then sends the public video URL to Supadata to retrieve captions or transcribe the audio. Transcription can take up to about two minutes per request in this app. [Supadata transcript documentation](https://docs.supadata.ai/get-transcript)
