import { timingSafeEqual } from "crypto";
import { revalidateTag } from "next/cache";
import { hostTag } from "@/lib/api";

/**
 * Called by the API after a publish (server/src/cms/site-hosts.service.ts) with the organization's hosts:
 * their cached pages expire at once instead of within a minute. Needs SITE_REVALIDATE_SECRET on both sides.
 */
export async function POST(request: Request) {
  const secret = process.env.SITE_REVALIDATE_SECRET;
  const given = request.headers.get("x-revalidate-secret") ?? "";
  if (!secret || given.length !== secret.length || !timingSafeEqual(Buffer.from(given), Buffer.from(secret))) {
    return Response.json({ revalidated: false }, { status: 401 });
  }
  const body = (await request.json().catch(() => null)) as { hosts?: unknown } | null;
  const hosts = (Array.isArray(body?.hosts) ? body.hosts : [])
    .filter((h): h is string => typeof h === "string" && /^[a-z0-9.-]{1,253}$/.test(h))
    .slice(0, 50);
  for (const host of hosts) revalidateTag(hostTag(host), { expire: 0 });
  return Response.json({ revalidated: hosts.length });
}
