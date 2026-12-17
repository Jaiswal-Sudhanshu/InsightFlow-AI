"use client";

import { useState, type FormEvent } from "react";

type Finding = {
  heading: string;
  explanation: string;
  evidence: { quote: string; url: string; seconds: number | null };
};

type Report = {
  title: string;
  source_url: string;
  summary: string;
  key_points: Finding[];
  discussions: Finding[];
  source_truncated: boolean;
  discarded_findings: number;
};

type Preview = { status: "preview"; title: string; source_url: string };

function sourceLabel(seconds: number | null) {
  if (seconds === null) return "Open source ↗";
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const rest = String(seconds % 60).padStart(2, "0");
  return hours ? `Watch at ${hours}:${String(minutes).padStart(2, "0")}:${rest} ↗`
    : `Watch at ${minutes}:${rest} ↗`;
}

function Findings({ title, findings }: { title: string; findings: Finding[] }) {
  if (!findings.length) return null;
  return (
    <section className="findings">
      <h3>{title}</h3>
      {findings.map(({ heading, explanation, evidence }, index) => (
        <article key={index}>
          <h4>{heading}</h4>
          <p>{explanation}</p>
          <blockquote>{evidence.quote}</blockquote>
          <a href={evidence.url} target="_blank" rel="noreferrer">{sourceLabel(evidence.seconds)}</a>
        </article>
      ))}
    </section>
  );
}

export default function Home() {
  const [url, setUrl] = useState("");
  const [sourceText, setSourceText] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState<Report | Preview | null>(null);
  const preview = result && "status" in result ? result : null;
  const report = result && !("status" in result) ? result : null;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setResult(null);
    setPending(true);
    try {
      const response = await fetch("/api/analysis", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: url.trim(), source_text: sourceText.trim() || null }),
      });
      const data = await response.json();
      if (!response.ok) {
        setError(typeof data.detail === "string" ? data.detail : "Check the source URL and text length.");
        return;
      }
      setResult(data);
    } catch {
      setError("The analysis service could not be reached. Try again.");
    } finally {
      setPending(false);
    }
  }

  return (
    <>
      <header className="topbar"><div className="topbar-inner"><span className="mark" aria-hidden="true">✳</span> InsightFlow AI</div></header>
      <main>
        <h1>Analyze a source</h1>
        <p className="intro">Pull key points and discussions from a YouTube video, podcast, or Substack post.</p>

        <form onSubmit={submit} aria-busy={pending}>
          <label htmlFor="url">Source URL</label>
          <input id="url" type="url" placeholder="https://…" value={url} maxLength={2048}
            onChange={(event) => setUrl(event.target.value)} required />

          <label htmlFor="transcript">Transcript or article text (optional)</label>
          <textarea id="transcript" rows={5} placeholder="Paste text or a timestamped transcript"
            aria-describedby="source-help" value={sourceText} maxLength={200000}
            onChange={(event) => setSourceText(event.target.value)} />
          <p id="source-help" className="help">Paste a link to analyze it. For YouTube, the app tries captions first and can transcribe the audio when needed.</p>
          <button disabled={pending}>{pending ? "Analyzing…" : "Analyze source"}</button>
          {pending && <p className="help" role="status">Getting the source text, then checking findings against it. Audio transcription can take a couple of minutes.</p>}
          {error && <p className="error" role="alert">{error}</p>}
        </form>

        {preview && (
          <section className="report" aria-live="polite">
            <div className="report-top">
              <h2>{preview.title}</h2>
              <a href={preview.source_url} target="_blank" rel="noreferrer">Watch on YouTube ↗</a>
            </div>
            <p>t’t available to this app. You can watch the video now or <a href="#transcript">add a transcript</a> to generate findings.</p>
          </section>
        )}

        {report && (
          <div className="report" aria-live="polite">
            <div className="report-top">
              <h2>{report.title}</h2>
              <a href={report.source_url} target="_blank" rel="noreferrer">Open source ↗</a>
            </div>
            {report.source_truncated && <p className="notice">The report covers an initial portion of this source.</p>}
            {report.discarded_findings > 0 && <p className="notice">Some findings were omitted because their quotes could not be matched.</p>}
            <section className="summary"><h3>Executive summary</h3><p>{report.summary}</p></section>
            <Findings title="Key points" findings={report.key_points} />
            <Findings title="Discussions" findings={report.discussions} />
          </div>
        )}
      </main>
    </>
  );
}
