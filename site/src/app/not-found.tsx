/** No website at this address: unknown host, or the organization's site is offline. */
export default function NotFound() {
  const local = process.env.NODE_ENV !== "production";
  return (
    <main className="nf">
      <h1>404</h1>
      <p>There is no website at this address.</p>
      {local && (
        <p style={{ marginTop: 16, fontSize: 14, color: "#4b5563" }}>
          On this computer: the website may not be published yet.{" "}
          <a href="http://localhost:3100/" style={{ color: "#2563eb" }}>See all local websites</a>
        </p>
      )}
    </main>
  );
}
