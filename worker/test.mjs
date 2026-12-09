import assert from "node:assert/strict";
import test from "node:test";
import worker from "./src/index.js";

function createMockEnv(initial = {}) {
  const store = new Map(Object.entries(initial));
  return {
    COUNTER_KEY: "total",
    VIEWS: {
      async get(key) {
        return store.has(key) ? store.get(key) : null;
      },
      async put(key, value) {
        store.set(key, String(value));
      },
    },
    store,
  };
}

test("GET /stats starts at 0 and does not increment on repeated calls", async () => {
  const env = createMockEnv();
  for (let i = 0; i < 2; i += 1) {
    const res = await worker.fetch(new Request("https://example.com/stats"), env);
    assert.equal(res.status, 200);
    assert.match(res.headers.get("content-type") ?? "", /application\/json/);
    assert.deepEqual(await res.json(), { views: 0 });
  }
  assert.equal(env.store.get("total"), undefined);
});

test("GET /pixel.svg returns uncached 1x1 SVG and increments KV", async () => {
  const env = createMockEnv();

  const res1 = await worker.fetch(new Request("https://example.com/pixel.svg"), env);
  assert.equal(res1.status, 200);
  assert.match(res1.headers.get("content-type") ?? "", /image\/svg\+xml/);
  const cacheControl = res1.headers.get("cache-control") ?? "";
  assert.match(cacheControl, /no-cache/);
  assert.match(cacheControl, /no-store/);
  assert.equal(res1.headers.get("x-profile-views"), "1");
  assert.match(await res1.text(), /^<svg\b/);

  const res2 = await worker.fetch(new Request("https://example.com/pixel.svg"), env);
  assert.equal(res2.status, 200);
  assert.equal(res2.headers.get("x-profile-views"), "2");

  const statsRes = await worker.fetch(new Request("https://example.com/stats"), env);
  assert.deepEqual(await statsRes.json(), { views: 2 });
});

test("HEAD /pixel.svg returns 200 without incrementing KV", async () => {
  const env = createMockEnv({ total: "5" });
  const res = await worker.fetch(
    new Request("https://example.com/pixel.svg", { method: "HEAD" }),
    env,
  );
  assert.equal(res.status, 200);
  assert.equal(env.store.get("total"), "5");
});

test("GET / returns status JSON without incrementing KV", async () => {
  const env = createMockEnv({ total: "7" });
  const res = await worker.fetch(new Request("https://example.com/"), env);
  assert.equal(res.status, 200);
  assert.deepEqual(await res.json(), {
    status: "ok",
    endpoints: ["/pixel.svg", "/stats"],
  });
  assert.equal(env.store.get("total"), "7");
});

test("GET /favicon.ico returns 404 without incrementing KV", async () => {
  const env = createMockEnv({ total: "7" });
  const res = await worker.fetch(new Request("https://example.com/favicon.ico"), env);
  assert.equal(res.status, 404);
  assert.equal(env.store.get("total"), "7");
});

test("POST /stats and POST /pixel.svg return 405 without incrementing KV", async () => {
  const env = createMockEnv({ total: "7" });

  const statsRes = await worker.fetch(
    new Request("https://example.com/stats", { method: "POST" }),
    env,
  );
  assert.equal(statsRes.status, 405);

  const pixelRes = await worker.fetch(
    new Request("https://example.com/pixel.svg", { method: "POST" }),
    env,
  );
  assert.equal(pixelRes.status, 405);
  assert.equal(env.store.get("total"), "7");
});
