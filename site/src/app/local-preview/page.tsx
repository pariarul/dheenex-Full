import { notFound } from "next/navigation";

/*
 * Local development only: http://localhost:3100 has no organization, so the proxy shows this start page instead
 * of a 404. It lists every organization with its website state and links to <slug>.localhost:3100, which the API
 * maps to that organization outside production. In production this page is never reached and answers 404.
 */

export const dynamic = "force-dynamic";
export const metadata = { title: "Local websites · DheeneX One" };

type Org = {
  slug: string;
  name: string;
  active: boolean;
  isPlatform: boolean;
  websiteModule: boolean;
  site: { name: string; status: string; publishedAt: string | null } | null;
  pages: { published: number; draft: number };
};

const API = (process.env.API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:5000").replace(/\/$/, "");
const ADMIN = (process.env.NEXT_PUBLIC_ADMIN_URL || "http://localhost:3000").replace(/\/$/, "");

async function load(): Promise<{ orgs: Org[] } | { error: string }> {
  try {
    const res = await fetch(`${API}/public/sites/local`, { cache: "no-store" });
    if (!res.ok) return { error: `The API answered ${res.status}. Restart the API server so it has the latest code.` };
    return { orgs: (await res.json()) as Org[] };
  } catch {
    return { error: `The API server is not running at ${API}. Start it: open a terminal in the server folder and run "npm run dev".` };
  }
}

function state(o: Org): { label: string; tone: string; text: string } {
  if (!o.active) return { label: "Organization suspended", tone: "red", text: "Activate the organization to show its website." };
  if (!o.websiteModule) return { label: "Website not in plan", tone: "gray", text: "Turn on the Website module for this organization (Super Admin → Organizations)." };
  if (!o.site) return { label: "No website yet", tone: "gray", text: "Open the admin → Website to create it." };
  if (o.site.status !== "PUBLISHED" || o.pages.published === 0)
    return { label: "Draft – not published", tone: "amber", text: "Open the admin → Website, finish the pages and click Publish." };
  return { label: "Published", tone: "green", text: `${o.pages.published} page${o.pages.published === 1 ? "" : "s"} online.` };
}

export default async function LocalPreview() {
  if (process.env.NODE_ENV === "production") notFound();
  const data = await load();

  return (
    <main className="lp">
      <header className="lp-head">
        <p className="lp-kicker">DheeneX One · local website preview</p>
        <h1>Organization websites</h1>
        <p className="lp-sub">
          <code>localhost:3100</code> belongs to no organization, so this page lists them. Each website opens at{" "}
          <code>&lt;organization&gt;.localhost:3100</code> on this computer. Online, it will be the organization&apos;s own address.
        </p>
      </header>

      {"error" in data ? (
        <div className="lp-error">{data.error}</div>
      ) : data.orgs.length === 0 ? (
        <div className="lp-error">No organizations found.</div>
      ) : (
        <ul className="lp-list">
          {data.orgs.map((o) => {
            const s = state(o);
            const url = `http://${o.slug}.localhost:3100`;
            const live = s.tone === "green";
            return (
              <li key={o.slug} className="lp-card">
                <div className="lp-row">
                  <div>
                    <h2>
                      {o.name}
                      {o.isPlatform && <span className="lp-tag">Platform</span>}
                    </h2>
                    <p className="lp-url">{url}</p>
                  </div>
                  <span className={`lp-badge lp-${s.tone}`}>{s.label}</span>
                </div>
                <p className="lp-text">
                  {s.text}
                  {o.site && o.pages.draft > 0 && ` ${o.pages.draft} draft page${o.pages.draft === 1 ? "" : "s"}.`}
                </p>
                <div className="lp-actions">
                  {live ? (
                    <a className="lp-btn lp-primary" href={url}>Open website</a>
                  ) : (
                    <a className="lp-btn lp-primary" href={`${ADMIN}/dashboard/website`}>Open Website editor</a>
                  )}
                  {live && <a className="lp-btn" href={`${ADMIN}/dashboard/website`}>Edit in admin</a>}
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </main>
  );
}
