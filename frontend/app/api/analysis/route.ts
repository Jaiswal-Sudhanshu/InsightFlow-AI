export const runtime = "nodejs";

export async function POST(request: Request) {
  const backend = process.env.INSIGHTFLOW_BACKEND_URL ?? "http://127.0.0.1:8000";
  const body = await request.text();

  if (body.length > 1_250_000) {
    return Response.json({ detail: "The request is too large." }, { status: 413 });
  }

  try {
    const response = await fetch(new URL("analysis", backend.endsWith("/") ? backend : backend + "/"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
      signal: AbortSignal.timeout(185_000),
      cache: "no-store",
    });
    return Response.json(await response.json(), { status: response.status });
  } catch {
    return Response.json(
      { detail: "The analysis service is unavailable or took too long to respond." },
      { status: 502 },
    );
  }
}
