export async function GET() {
  const backend = process.env.INSIGHTFLOW_BACKEND_URL ?? "http://127.0.0.1:8000";
  try {
    const response = await fetch(new URL("health", backend.endsWith("/") ? backend : backend + "/"), {
      cache: "no-store",
      signal: AbortSignal.timeout(3000),
    });
    if (response.ok) return Response.json({ status: "ok" });
  } catch {
    // The backend may still be starting.
  }
  return Response.json({ status: "unavailable" }, { status: 503 });
}
