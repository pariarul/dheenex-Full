import type { Metadata } from "next";
import Link from "next/link";
import { assetUrl, cleanHost, getSite, siteOrigin } from "@/lib/api";

type Params = { params: Promise<{ host: string }> };

const FONTS: Record<string, string> = {
  sans: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
  serif: 'Georgia, Cambria, "Times New Roman", Times, serif',
  rounded: 'ui-rounded, "SF Pro Rounded", "Nunito", "Segoe UI", system-ui, sans-serif',
};

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const host = cleanHost((await params).host);
  const site = await getSite(host);
  const title = site.seo.title || site.name;
  return {
    metadataBase: new URL(siteOrigin(host)),
    title: { default: title, template: `%s | ${title}` },
    description: site.seo.description ?? undefined,
    icons: site.seo.faviconUrl ? { icon: assetUrl(site.seo.faviconUrl) } : undefined,
    openGraph: {
      siteName: site.name,
      type: "website",
      images: site.seo.ogImageUrl ? [assetUrl(site.seo.ogImageUrl)] : undefined,
    },
  };
}

const isInternal = (href: string) => href.startsWith("/") || href.startsWith("#");

function NavLink({ href, children, className }: { href: string; children: React.ReactNode; className?: string }) {
  return isInternal(href) ? (
    <Link href={href} className={className}>{children}</Link>
  ) : (
    <a href={href} className={className} rel="noopener noreferrer" target="_blank">{children}</a>
  );
}

/** Header, footer and the organization's colours around every page of one website. */
export default async function SiteLayout({ children, params }: Params & { children: React.ReactNode }) {
  const host = cleanHost((await params).host);
  const site = await getSite(host);
  const primary = /^#[0-9a-f]{6}$/i.test(site.theme.primaryColor) ? site.theme.primaryColor : "#2563eb";
  const style = { "--primary": primary, "--font": FONTS[site.theme.font] ?? FONTS.sans } as React.CSSProperties;
  const f = site.footer;
  const year = new Date().getFullYear();

  return (
    <div className="site" style={style}>
      <header className="site-header">
        <div className="container header-inner">
          <Link href="/" className="brand">
            {site.theme.logoUrl ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={assetUrl(site.theme.logoUrl)} alt={site.name} className="brand-logo" />
            ) : (
              <span>{site.name}</span>
            )}
          </Link>
          {site.menus.header.length > 0 && (
            <nav aria-label="Main" className="nav">
              {site.menus.header.map((l, i) => <NavLink key={i} href={l.href}>{l.label}</NavLink>)}
            </nav>
          )}
        </div>
      </header>

      <main className="site-main">{children}</main>

      <footer className="site-footer">
        <div className="container footer-grid">
          <div>
            <p className="footer-name">{site.name}</p>
            {f.text && <p>{f.text}</p>}
          </div>
          {(f.email || f.phone || f.address) && (
            <div>
              {f.address && <p>{f.address}</p>}
              {f.phone && <p><a href={`tel:${f.phone.replace(/[^+\d]/g, "")}`}>{f.phone}</a></p>}
              {f.email && <p><a href={`mailto:${f.email}`}>{f.email}</a></p>}
            </div>
          )}
          {(site.menus.footer.length > 0 || (f.social?.length ?? 0) > 0) && (
            <div className="footer-links">
              {site.menus.footer.map((l, i) => <NavLink key={`m${i}`} href={l.href}>{l.label}</NavLink>)}
              {f.social?.map((s, i) => <a key={`s${i}`} href={s.url} rel="noopener noreferrer" target="_blank">{s.label}</a>)}
            </div>
          )}
        </div>
        <div className="container footer-bottom">© {year} {site.organization.name}</div>
      </footer>
    </div>
  );
}
