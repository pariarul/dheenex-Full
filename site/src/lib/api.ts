import { notFound } from "next/navigation";

/* Reads published websites from the DheeneX One API (server/src/cms, GET /public/sites). Server-side only. */

export type Link = { label: string; href: string };
export type Theme = { primaryColor: string; font: "sans" | "serif" | "rounded"; logoUrl?: string };
export type SiteShell = {
  name: string;
  organization: { name: string; type: string };
  seo: { title: string | null; description: string | null; ogImageUrl: string | null; faviconUrl: string | null };
  theme: Theme;
  footer: { text?: string; email?: string; phone?: string; address?: string; social?: { label: string; url: string }[] };
  menus: { header: Link[]; footer: Link[] };
  pages: { path: string; title: string; noIndex: boolean; publishedAt: string | null }[];
  publishedAt: string | null;
};
export type Section = { id: string; type: string; data: Record<string, any>; items?: Record<string, any>[] };
export type Page = {
  path: string;
  title: string;
  seoTitle?: string | null;
  seoDescription?: string | null;
  ogImageUrl?: string | null;
  noIndex?: boolean;
  publishedAt: string | null;
  sections: Section[];
};

/** Seconds a rendered page is served from cache before it is refreshed in the background ("Publish" refreshes at once). */
export const REVALIDATE_SECONDS = 60;

const API = (process.env.API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:5000").replace(/\/$/, "");

/** Cache tag for everything rendered for one host; the revalidate route clears it after a publish. */
export const hostTag = (host: string) => `host:${host}`;

async function get<T>(path: string, host: string): Promise<T | null> {
  const res = await fetch(`${API}${path}`, { next: { revalidate: REVALIDATE_SECONDS, tags: [hostTag(host)] } });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`API ${res.status} for ${path}`);
  return (await res.json()) as T;
}

/** A host name as the proxy passes it: lower-case, no port. Anything else is not a site. */
export function cleanHost(raw: string): string {
  const host = decodeURIComponent(raw).toLowerCase();
  if (!/^[a-z0-9.-]{1,253}$/.test(host)) notFound();
  return host;
}

export async function getSite(host: string): Promise<SiteShell> {
  const site = await get<SiteShell>(`/public/sites?host=${encodeURIComponent(host)}`, host);
  if (!site) notFound();
  return site;
}

export async function getPage(host: string, slug: string[] = []): Promise<Page> {
  const path = slug.map((s) => decodeURIComponent(s)).join("/");
  if (path.length > 200) notFound();
  const page = await get<Page>(`/public/sites/page?host=${encodeURIComponent(host)}&path=${encodeURIComponent(path)}`, host);
  if (!page) notFound();
  return page;
}

/** Uploaded images are API paths (/uploads/...) locally, or absolute URLs on R2. */
export function assetUrl(url?: string | null): string {
  if (!url) return "";
  if (url.startsWith("/uploads/")) return `${(process.env.NEXT_PUBLIC_API_URL || API).replace(/\/$/, "")}${url}`;
  return url;
}

/** Public origin of a site, for canonical URLs, the sitemap and share images (SITE_SCHEME / SITE_PORT for local setups). */
export const siteOrigin = (host: string) =>
  `${process.env.SITE_SCHEME || (process.env.NODE_ENV === "production" ? "https" : "http")}://${host}${process.env.SITE_PORT ? `:${process.env.SITE_PORT}` : ""}`;
