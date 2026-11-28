import Link from "next/link";

/** A page that doesn't exist (or isn't published) on a site that does: shown inside the site's header and footer. */
export default function PageNotFound() {
  return (
    <section className="section narrow nf-page">
      <h1>Page not found</h1>
      <p>The page you are looking for doesn&apos;t exist or has moved.</p>
      <Link className="btn" href="/">Go to the home page</Link>
    </section>
  );
}
