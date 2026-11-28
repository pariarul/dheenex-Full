"use client";

import { useState } from "react";

type D = Record<string, any>;
const str = (v: unknown) => (typeof v === "string" ? v : "");

const API = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:5000").replace(/\/$/, "");

/**
 * Posts to the API's public enquiries endpoint (POST /enquiries) straight from the visitor's browser. The API files
 * the enquiry under the organization this site's address (the request's Origin) belongs to; it appears on that
 * organization's Enquiries page. No cookies are sent.
 */
export default function ContactForm({ data }: { data: D }) {
  const [state, setState] = useState<"idle" | "sending" | "sent">("idle");
  const [error, setError] = useState("");

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const value = (k: string) => String(form.get(k) ?? "").trim();
    // A field people can't see: bots fill it, people don't
    if (value("website")) return setState("sent");
    setState("sending");
    setError("");
    try {
      const res = await fetch(`${API}/enquiries`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "omit",
        body: JSON.stringify({
          type: data.enquiryType === "Student" ? "Student" : "Client",
          name: value("name"),
          email: value("email"),
          mobile: value("mobile"),
          ...(value("message") ? { companyDetail: value("message").slice(0, 1000) } : {}),
        }),
      });
      if (res.status === 429) throw new Error("Too many messages. Please try again in a minute.");
      if (!res.ok) {
        const body = await res.json().catch(() => null);
        const msg = Array.isArray(body?.message) ? body.message.join(", ") : body?.message;
        throw new Error(typeof msg === "string" && msg ? msg : "Could not send your message. Please try again.");
      }
      setState("sent");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not send your message.");
      setState("idle");
    }
  }

  return (
    <section className="section narrow" id="contact">
      {str(data.heading) && <h2>{str(data.heading)}</h2>}
      {str(data.intro) && <p className="intro">{str(data.intro)}</p>}
      {state === "sent" ? (
        <p className="notice" role="status">{str(data.successMessage) || "Thank you. We will be in touch soon."}</p>
      ) : (
        <form className="form" onSubmit={submit}>
          <div className="form-row">
            <label>
              <span>Name</span>
              <input name="name" required maxLength={100} autoComplete="name" />
            </label>
            <label>
              <span>Email</span>
              <input name="email" type="email" required maxLength={200} autoComplete="email" />
            </label>
          </div>
          <label>
            <span>Phone</span>
            <input name="mobile" type="tel" required pattern="[+0-9 ()\-]{7,20}" title="7 to 20 digits" maxLength={20} autoComplete="tel" />
          </label>
          <label>
            <span>Message</span>
            <textarea name="message" rows={4} maxLength={1000} />
          </label>
          <label className="hp" aria-hidden="true">
            <span>Website</span>
            <input name="website" tabIndex={-1} autoComplete="off" />
          </label>
          {error && <p className="error" role="alert">{error}</p>}
          <button className="btn" type="submit" disabled={state === "sending"}>
            {state === "sending" ? "Sending…" : str(data.buttonLabel) || "Send"}
          </button>
        </form>
      )}
    </section>
  );
}
