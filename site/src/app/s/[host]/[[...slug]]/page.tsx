import type { Metadata } from "next";
import Blocks from "@/components/Blocks";
import { assetUrl, cleanHost, getPage, getSite } from "@/lib/api";

type Params = { params: Promise<{ host: string; slug?: string[] }> };

// Incremental Static Regeneration: each host + path is rendered on its first visit, then served from cache and
// refreshed at most once a minute, or at once when the API reports a publish (api/revalidate).
export const revalidate = 60;
export const dynamicParams = true;
export async function generateStaticParams() {
  return [];
}

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { host: raw, slug } = await params;
  const host = cleanHost(raw);
  const [site, page] = await Promise.all([getSite(host), getPage(host, slug)]);
  const isHome = page.path === "/";
  const description = page.seoDescription || site.seo.description || undefined;
  const image = page.ogImageUrl || site.seo.ogImageUrl;
  return {
    // The home page uses the site title alone; other pages "<page> | <site>"
    title: page.seoTitle ? { absolute: page.seoTitle } : isHome ? { absolute: site.seo.title || site.name } : page.title,
    description,
    alternates: { canonical: page.path },
    robots: page.noIndex ? { index: false, follow: true } : undefined,
    openGraph: { title: page.seoTitle || page.title, description, url: page.path, images: image ? [assetUrl(image)] : undefined },
  };
}

export default async function SitePage({ params }: Params) {
  const { host: raw, slug } = await params;
  const page = await getPage(cleanHost(raw), slug);
  return <Blocks sections={page.sections} />;
}
