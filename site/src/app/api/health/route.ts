/**
 * Liveness for Docker / Kubernetes / the reverse proxy (deploy/). Says only that this process serves requests:
 * no host lookup, no API call, so a slow API never restarts the renderer.
 */
export const dynamic = "force-dynamic";

export function GET() {
  return Response.json({ status: "ok" }, { headers: { "Cache-Control": "no-store" } });
}
