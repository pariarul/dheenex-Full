import { cleanHost, getSite, siteOrigin } from "@/lib/api";

export const revalidate = 300;

export async function GET(_req: Request, { params }: { params: Promise<{ host: string }> }) {
  const host = cleanHost((await params).host);
  await getSite(host);
  return new Response(`User-agent: *\nAllow: /\nSitemap: ${siteOrigin(host)}/sitemap.xml\n`, { headers: { "Content-Type": "text/plain; charset=utf-8" } });
}
