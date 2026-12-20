// Cloudflare Worker: serves the static site from web/ and forwards /api/* to the
// Evidence Check API on Modal. The Modal origin lives in the API_ORIGIN secret, so it
// never appears in the public site or repo. Nothing is stored here.

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!url.pathname.startsWith("/api/")) return env.ASSETS.fetch(request);
    if (!env.API_ORIGIN) return Response.json({ detail: "Live API is not configured." }, { status: 503 });

    const target = new URL(url.pathname + url.search, env.API_ORIGIN);
    const headers = new Headers(request.headers);
    headers.delete("cookie");
    // The API rate-limits per client using the first X-Forwarded-For address.
    headers.set("x-forwarded-for", request.headers.get("cf-connecting-ip") || "unknown");
    return fetch(target, { method: request.method, headers, body: request.body, redirect: "manual" });
  },
};
