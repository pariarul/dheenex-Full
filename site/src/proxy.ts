import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

/**
 * Every visitor request is rewritten to /s/<host>/<path>, so one build serves all organizations and each host gets
 * its own cached pages. The API maps the host to an organization (subdomain or verified custom domain) and answers
 * 404 for anything else.
 *
 * The original path is always kept under the host prefix, so a visitor typing /s/other-host/... on one site only
 * asks that site for a page called "s/other-host/..." (which doesn't exist) and never sees another organization's site.
 */
export function proxy(request: NextRequest) {
  const host = (request.headers.get("host") ?? "").toLowerCase().split(":")[0];
  if (!/^[a-z0-9.-]{1,253}$/.test(host)) return new NextResponse("Not found", { status: 404 });
  const url = request.nextUrl.clone();
  // Local development: localhost itself is no organization's site, so its home shows the list of local websites
  if (process.env.NODE_ENV !== "production" && (host === "localhost" || host === "127.0.0.1") && request.nextUrl.pathname === "/") {
    url.pathname = "/local-preview";
    return NextResponse.rewrite(url);
  }
  url.pathname = `/s/${host}${request.nextUrl.pathname === "/" ? "" : request.nextUrl.pathname}`;
  return NextResponse.rewrite(url);
}

export const config = {
  // Next's own assets, the revalidate hook and the container health check (deploy/) are served as they are
  matcher: ["/((?!_next/|api/revalidate$|api/health$|favicon.ico$).*)"],
};
