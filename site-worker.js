// Static host for the FitMatch AI showcase (site/).
// Serves the uploaded assets and falls back to index.html for pretty paths.

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    let response = await env.ASSETS.fetch(request);

    if (response.status === 404 && !url.pathname.includes(".")) {
      response = await env.ASSETS.fetch(
        new Request(new URL("/index.html", url).toString(), request),
      );
    }

    const headers = new Headers(response.headers);
    headers.set("X-Content-Type-Options", "nosniff");
    headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
    headers.set("X-Frame-Options", "SAMEORIGIN");
    return new Response(response.body, { status: response.status, headers });
  },
};
