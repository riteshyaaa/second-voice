// Exercise native worker waiting and recovery against a loopback version fixture.
const { chromium } = require(
  process.env.PLAYWRIGHT_CORE_PATH || "playwright-core",
);
const { createServer } = require("node:http");
const assert = require("node:assert/strict");
const front = "http://localhost:13000";
async function run() {
  const ctx = await chromium.launchPersistentContext("", {
    executablePath: process.env.CHROMIUM_PATH,
  });
  const original = await (await fetch(front + "/sw.js")).text();
  let worker = original;
  const server = createServer(async (req, res) => {
    if (req.url === "/sw.js") {
      res.writeHead(200, {
        "Content-Type": "text/javascript",
        "Cache-Control": "no-store",
      });
      res.end(worker);
      return;
    }
    const r = await fetch(front + req.url);
    res.writeHead(r.status, {
      "Content-Type": r.headers.get("content-type") || "text/plain",
    });
    res.end(Buffer.from(await r.arrayBuffer()));
  });
  ctx.setDefaultTimeout(8000);
  try {
    const first = await ctx.newPage();
    await first.goto(front + "/write");
    await first.waitForFunction(() =>
      document.querySelector("#ready").textContent.includes("initialized"),
    );
    const cdp = await ctx.newCDPSession(first);
    console.log(
      "persistent profile",
      await cdp.send("Page.getInstallabilityErrors"),
    );
    await first.close();
    await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
    const url = "http://127.0.0.1:" + server.address().port + "/write";
    const a = await ctx.newPage(),
      b = await ctx.newPage();
    worker = original.replace(
      'caches.open(name).then(cache => cache.put("/write", documentResponse()))',
      'Promise.reject(new DOMException("Quota","QuotaExceededError"))',
    );
    assert.notEqual(worker, original);
    await a.goto(url);
    await a.waitForFunction(
      () =>
        document.body.textContent.includes("Setup failed") ||
        document.body.textContent.includes("setup failed"),
    );
    await a.fill("#draft", "Still available");
    await a.click("#show");
    assert.equal(await a.textContent("#message"), "Still available");
    worker = original;
    await a.goto(url);
    await a.waitForFunction(() =>
      document.querySelector("#ready").textContent.includes("initialized"),
    );
    // ready can resolve while the first worker is still activating.
    await a.waitForFunction(async () =>
      (await navigator.serviceWorker.ready).active?.state === "activated");
    await a.reload();
    await b.goto(url);
    for (const tab of [a, b])
      await tab.waitForFunction(() => navigator.serviceWorker.controller?.state === "activated");
    await a.fill("#draft", "Keep me");
    await b.evaluate(async () => {
      await caches.open("unrelated");
    });
    worker = "throw new Error('broken update')";
    assert.equal(
      await b.evaluate(async () => {
        try {
          await (await navigator.serviceWorker.ready).update();
          return true;
        } catch {
          return false;
        }
      }),
      false,
    );
    worker = original
      .replace("const name = prefix +", "const name = prefix + 'next-' +")
      .replace("Quick phrases", "Updated phrases");
    assert.notEqual(worker, original);
    await b.evaluate(async () => {
      await (await navigator.serviceWorker.ready).update();
    });
    await b.waitForFunction(
      async () => !!(await navigator.serviceWorker.ready).waiting,
    );
    await a.waitForFunction(async () =>
      (await navigator.serviceWorker.ready).waiting?.state === "installed");
    await b.close();
    assert.equal(await a.inputValue("#draft"), "Keep me");
    assert.equal(await a.textContent("h2"), "Quick phrases");
    assert.equal(
      await a.evaluate(
        async () => !!(await navigator.serviceWorker.ready).waiting,
      ),
      true,
    );
    await a.close();
    const next = await ctx.newPage();
    await next.goto(url);
    await next.waitForFunction(
      () => document.querySelector("h2").textContent === "Updated phrases",
    );
    const keys = await next.evaluate(() => caches.keys());
    assert(keys.includes("unrelated"));
    assert.equal(keys.length, 2);
    assert(keys.some((k) => k.startsWith("second-voice-write-next-")));
    console.log(
      "PASS failed update, waiting across tabs, activation and owned cleanup",
    );
  } finally {
    server.close();
    await ctx.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
