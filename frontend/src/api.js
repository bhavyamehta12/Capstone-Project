let csrf = "";
export function sessionToken(value) {
  csrf = value || "";
}
/** Same-origin JSON commands. Only the server can authorize a resource. */
export async function api(path, method = "GET", data) {
  const r = await fetch("/api" + path, {
    method,
    headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
    body: data ? JSON.stringify(data) : undefined,
  });
  if (r.status === 204) return null;
  const body = await r.json().catch(() => null);
  if (!r.ok || !body) {
    if (r.status === 401 && !path.startsWith("/auth/"))
      window.dispatchEvent(new Event("expired"));
    const e = new Error(body?.detail || "Service unavailable. Please retry.");
    e.status = r.status;
    throw e;
  }
  return body;
}
export const label = (s) =>
  s
    ? s
        .replaceAll("_", " ")
        .toLowerCase()
        .replace(/\b\w/g, (c) => c.toUpperCase())
    : "—";
export const date = (v) =>
  v
    ? new Date(v).toLocaleString("en-IN", {
        timeZone: "Asia/Kolkata",
        day: "numeric",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        hour12: false,
      }) + " IST"
    : "—";
