import Link from "next/link";
import { assetUrl, type Section } from "@/lib/api";
import ContactForm from "./ContactForm";

/*
 * One component per CMS block type (server/src/cms/blocks.ts). Everything is rendered as text by React, never as
 * HTML, and links were already limited to http(s), site paths, mailto: and tel: by the API.
 */

type D = Record<string, any>;
const str = (v: unknown) => (typeof v === "string" ? v : "");
/** Escapes what could end a quoted CSS url("…"). */
const cssUrl = (u: string) => u.replace(/["\\\n\r]/g, (c) => encodeURIComponent(c));

function SmartLink({ href, className, children }: { href: string; className?: string; children: React.ReactNode }) {
  if (href.startsWith("/")) return <Link href={href} className={className}>{children}</Link>;
  const external = /^https?:/i.test(href);
  return <a href={href} className={className} {...(external ? { target: "_blank", rel: "noopener noreferrer" } : {})}>{children}</a>;
}

/** Blank lines separate paragraphs; single line breaks stay line breaks. */
function Paragraphs({ text }: { text: string }) {
  return (
    <>
      {text
        .split(/\n\s*\n/)
        .map((p) => p.trim())
        .filter(Boolean)
        .map((p, i) => (
          <p key={i}>
            {p.split("\n").map((line, j, all) => (
              <span key={j}>
                {line}
                {j < all.length - 1 && <br />}
              </span>
            ))}
          </p>
        ))}
    </>
  );
}

function Hero({ data, first }: { data: D; first: boolean }) {
  const image = assetUrl(str(data.imageUrl));
  const Heading = first ? "h1" : "h2";
  return (
    <section
      className={`hero ${image ? "hero-image" : ""} ${data.align === "left" ? "hero-left" : ""}`}
      style={image ? { backgroundImage: `linear-gradient(rgba(0,0,0,.45), rgba(0,0,0,.45)), url("${cssUrl(image)}")` } : undefined}
    >
      <div className="container">
        {str(data.heading) && <Heading>{str(data.heading)}</Heading>}
        {str(data.subheading) && <p className="lead">{str(data.subheading)}</p>}
        {str(data.buttonLabel) && str(data.buttonHref) && (
          <SmartLink href={str(data.buttonHref)} className="btn btn-lg">{str(data.buttonLabel)}</SmartLink>
        )}
      </div>
    </section>
  );
}

function Text({ data, first }: { data: D; first: boolean }) {
  const Heading = first ? "h1" : "h2";
  return (
    <section className="section narrow">
      {str(data.heading) && <Heading>{str(data.heading)}</Heading>}
      <div className="prose"><Paragraphs text={str(data.body)} /></div>
    </section>
  );
}

function Image({ data }: { data: D }) {
  const src = assetUrl(str(data.url));
  if (!src) return null;
  return (
    <section className={`section ${data.width === "wide" ? "" : "narrow"}`}>
      <figure className="figure">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={src} alt={str(data.alt)} loading="lazy" decoding="async" />
        {str(data.caption) && <figcaption>{str(data.caption)}</figcaption>}
      </figure>
    </section>
  );
}

function Gallery({ data }: { data: D }) {
  const images = (Array.isArray(data.images) ? data.images : []) as D[];
  if (!images.length) return null;
  return (
    <section className="section">
      {str(data.heading) && <h2>{str(data.heading)}</h2>}
      <div className="gallery">
        {images.map((img, i) => (
          <figure key={i} className="gallery-item">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={assetUrl(str(img.url))} alt={str(img.alt)} loading="lazy" decoding="async" />
            {str(img.caption) && <figcaption>{str(img.caption)}</figcaption>}
          </figure>
        ))}
      </div>
    </section>
  );
}

const fmtDate = (d?: string | null) => (d ? new Date(d).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : null);

function Courses({ data, items = [] }: { data: D; items?: D[] }) {
  return (
    <section className="section">
      {str(data.heading) && <h2>{str(data.heading)}</h2>}
      {str(data.intro) && <p className="intro">{str(data.intro)}</p>}
      {items.length === 0 ? (
        <p className="muted">New batches will be announced soon.</p>
      ) : (
        <div className="list">
          {items.map((c) => (
            <article key={c.id} className="list-item">
              <div>
                <h3>{str(c.courseName)}</h3>
                <p className="muted">{[c.batchType, c.batchTiming, c.studyMode].filter(Boolean).join(" · ")}</p>
                {c.trainer && <p className="muted">Trainer: {str(c.trainer)}</p>}
              </div>
              <div className="list-meta">
                {fmtDate(c.startDate) && <span>Starts {fmtDate(c.startDate)}</span>}
                <span className="tag">{str(c.status)}</span>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

function Colleges({ data, items = [] }: { data: D; items?: D[] }) {
  return (
    <section className="section">
      {str(data.heading) && <h2>{str(data.heading)}</h2>}
      {str(data.intro) && <p className="intro">{str(data.intro)}</p>}
      {items.length === 0 ? (
        <p className="muted">Coming soon.</p>
      ) : (
        <div className="list cols">
          {items.map((c) => (
            <article key={c.id} className="list-item">
              <div>
                <h3>{str(c.name)}</h3>
                {c.city && <p className="muted">{str(c.city)}</p>}
              </div>
              {c.website && <a href={str(c.website)} target="_blank" rel="noopener noreferrer">Website</a>}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

export default function Blocks({ sections }: { sections: Section[] }) {
  // The first heading on a page is its <h1>, for search engines and screen readers
  const firstHeading = sections.findIndex((s) => (s.type === "HERO" || s.type === "TEXT") && str(s.data?.heading));
  return (
    <>
      {sections.map((s, i) => {
        const first = i === firstHeading;
        switch (s.type) {
          case "HERO": return <Hero key={s.id} data={s.data} first={first} />;
          case "TEXT": return <Text key={s.id} data={s.data} first={first} />;
          case "IMAGE": return <Image key={s.id} data={s.data} />;
          case "GALLERY": return <Gallery key={s.id} data={s.data} />;
          case "CONTACT_FORM": return <ContactForm key={s.id} data={s.data} />;
          case "COURSES": return <Courses key={s.id} data={s.data} items={s.items} />;
          case "COLLEGES": return <Colleges key={s.id} data={s.data} items={s.items} />;
          default: return null;
        }
      })}
    </>
  );
}
