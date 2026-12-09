const PIXEL_SVG =
  '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>';

const NO_CACHE_HEADERS = {
  "Cache-Control": "max-age=0, no-cache, no-store, must-revalidate",
  Pragma: "no-cache",
  Expires: "0",
};

async function readViews(env) {
  const key = env.COUNTER_KEY || "total";
  const raw = await env.VIEWS.get(key);
  const n = Number.parseInt(raw ?? "0", 10);
  return Number.isFinite(n) && n >= 0 ? n : 0;
}

function jsonResponse(payload, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
      ...extraHeaders,
    },
  });
}

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    const key = env.COUNTER_KEY || "total";

    if (pathname === "/pixel.svg") {
      if (request.method === "HEAD") {
        return new Response(null, {
          status: 200,
          headers: {
            "Content-Type": "image/svg+xml; charset=utf-8",
            ...NO_CACHE_HEADERS,
          },
        });
      }
      if (request.method === "GET") {
        const current = await readViews(env);
        const next = current + 1;
        await env.VIEWS.put(key, String(next));
        return new Response(PIXEL_SVG, {
          status: 200,
          headers: {
            "Content-Type": "image/svg+xml; charset=utf-8",
            "X-Profile-Views": String(next),
            ...NO_CACHE_HEADERS,
          },
        });
      }
      return jsonResponse({ error: "method not allowed" }, 405, {
        Allow: "GET, HEAD",
      });
    }

    if (pathname === "/stats") {
      if (request.method !== "GET") {
        return jsonResponse({ error: "method not allowed" }, 405, {
          Allow: "GET",
        });
      }
      const views = await readViews(env);
      return jsonResponse({ views }, 200);
    }

    if (pathname === "/") {
      if (request.method !== "GET") {
        return jsonResponse({ error: "method not allowed" }, 405, {
          Allow: "GET",
        });
      }
      return jsonResponse(
        { status: "ok", endpoints: ["/pixel.svg", "/stats"] },
        200,
      );
    }

    return jsonResponse({ error: "not found" }, 404);
  },
};
