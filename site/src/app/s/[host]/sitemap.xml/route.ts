import { cleanHost, getSite, siteOrigin } from "@/lib/api";

export const revalidate = 300;

const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

/** Published, indexable pages of this host's website. */
export async function GET(_req: Request, { params }: { params: Promise<{ host: string }> }) {
  const host = cleanHost((await params).host);
  const site = await getSite(host);
  const origin = siteOrigin(host);
  const urls = site.pages
    .filter((p) => !p.noIndex)
    .map((p) => `<url><loc>${esc(origin + p.path)}</loc>${p.publishedAt ? `<lastmod>${new Date(p.publishedAt).toISOString()}</lastmod>` : ""}</url>`)
    .join("");
  return new Response(`<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${urls}</urlset>`, {
    headers: { "Content-Type": "application/xml; charset=utf-8" },
  });
}
