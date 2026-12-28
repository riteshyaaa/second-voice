// Production test build and disposable loopback API only (see phase11-results).
const assert = require("node:assert/strict");
const { randomUUID } = require("node:crypto");
const { chromium } = require(
  process.env.PLAYWRIGHT_CORE_PATH || "playwright-core",
);
const baseURL = "http://localhost:13000";
const api = "http://localhost:18000/api/v1";
async function switchTestServer(request, ready) {
  const dir = process.env.SV_OFFLINE_CONTROL;
  if (!dir) return; // Standalone runs only emulate offline mode.
  const fs = require("node:fs");
  const path = require("node:path");
  fs.writeFileSync(path.join(dir, request), "", { flag: "wx" });
  for (let i = 0; i < 450; i++) {
    if (fs.existsSync(path.join(dir, ready))) return;
    await new Promise(resolve => setTimeout(resolve, 100));
  }
  throw new Error("Disposable server did not acknowledge " + request);
}
async function main() {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH,
  });
  const context = await browser.newContext({
    baseURL,
    reducedMotion: "reduce",
  });
  const page = await context.newPage();
  context.setDefaultTimeout(8000);
  const accounts = [];
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.name));
  const status = (text) =>
    page.locator("#status").filter({ hasText: text }).waitFor();
  const inspect = async () => {
    const result = await page.evaluate(async () => {
      const names = await caches.keys();
      const entries = await Promise.all(
        names.map(async (name) => {
          const c = await caches.open(name);
          return Promise.all(
            (await c.keys()).map(async (r) => {
              const body = await (await c.match(r)).text();
              return [
                new URL(r.url).pathname,
                new Blob([body]).size,
                body.includes("PRIVATE_TEST"),
              ];
            }),
          );
        }),
      );
      return {
        entries,
        keys: Object.keys(localStorage),
        session: Object.keys(sessionStorage),
        db: (await indexedDB.databases()).length,
      };
    });
    assert.equal(result.entries.length, 1);
    assert.equal(result.entries[0].length, 1);
    assert.equal(result.entries[0][0][0], "/write");
    assert.equal(result.entries[0][0][2], false);
    assert(
      result.keys.every((k) => k === "sv_session" || k.startsWith("sv_display_")),
    );
    assert.deepEqual(result.session, []);
    assert.equal(result.db, 0);
    console.log(JSON.stringify(result));
  };
  try {
    const manifest = await (
      await page.request.get("/manifest.webmanifest")
    ).json();
    assert.equal(manifest.scope, "/");
    assert.equal(manifest.orientation, "any");
    for (const icon of manifest.icons) {
      const bytes = await (await page.request.get(icon.src)).body();
      assert.equal(
        bytes.readUInt32BE(16) + "x" + bytes.readUInt32BE(20),
        icon.sizes,
      );
    }
    assert.equal(manifest.start_url, "/");
    assert.equal(manifest.display, "standalone");
    assert(manifest.icons.some((i) => i.purpose === "maskable"));
    await page.goto("/");
    await page.getByRole("heading", {name: /Your words.*Your pace/}).waitFor();
    const start = Date.now();
    await page.goto("/write");
    console.log(
      "cold ms",
      Date.now() - start,
      await page.evaluate(() => {
        const n = performance.getEntriesByType("navigation")[0];
        return [n.transferSize, n.decodedBodySize];
      }),
    );
    await page.waitForFunction(() =>
      document.querySelector("#ready").textContent.includes("initialized"),
    );
    console.log("ready from start ms", Date.now() - start);
    await status("Server reachable");
    assert.match(await page.textContent("#inference"), /not the primary/);
    const cdp = await context.newCDPSession(page);
    console.log(
      "installability",
      await cdp.send("Page.getInstallabilityErrors"),
    );
    await cdp.detach();
    console.log(await page.locator("#voices").textContent());
    await inspect();
    for (let i = 0; i < 2; i++) {
      const r = await page.request.post(api + "/auth/register", {
        data: { email: randomUUID() + "@example.com", password: randomUUID() },
      });
      const token = (await r.json()).access_token;
    await page.context().addCookies([{ name: "sv_dev", value: token, url: "http://localhost:18000", httpOnly: true, sameSite: "Strict" }]);
    const marker = require("node:crypto").createHash("sha256").update(token).digest("hex");
      assert.equal(r.headers()["cache-control"], "no-store");
      assert.ok(token);
      accounts.push({ Authorization: "Bearer " + token });
      await page.evaluate((t) => localStorage.setItem("sv_session", t), marker);
      await page.evaluate(() =>
        sessionStorage.setItem("sv_pending_audio", '{"audioId":1}'),
      );
      await page.goto("/board");
      await page.getByText("Please wait.", { exact: true }).first().waitFor();
      const privateText = "  PRIVATE_TEST Riya दवा 5 mg nahi <img src=x>  ";
      if (!i) {
        await page.getByLabel("Card label").fill("Urgent");
        await page.getByLabel("Card phrase").fill(privateText);
        await page.getByRole("button", {name:"Add card"}).click();
        const card = page.getByRole("button", {name:/Review:.*PRIVATE_TEST/});
        await card.waitFor();
        const writes = [];
        const monitor = r => { if (r.method() !== "GET") writes.push(r.url()); };
        page.on("request", monitor);
        await page.setViewportSize({width:320,height:640});
        await page.evaluate(() => {document.documentElement.style.fontSize="200%";});
        await page.getByLabel("Search account cards").fill("Urgent");
        await card.press("Enter");
        const review = page.getByLabel("Review message");
        assert(await review.evaluate(el => document.activeElement === el));
        assert.equal(await review.inputValue(), privateText);
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),320);
        const edited = privateText + " STOP";
        await review.fill(edited);
        assert(await page.getByRole("button",{name:"Confirm and speak card"}).isDisabled());
        await page.getByRole("button",{name:"Show message"}).press("Space");
        assert.equal(await page.locator("dialog p").textContent(), edited);
        assert.equal(await page.locator("dialog img").count(),0);
        await page.keyboard.press("Escape");
        await page.getByRole("button",{name:"Cancel and clear"}).press("Enter");
        assert.equal(await review.inputValue(),"");
        page.off("request",monitor);
        assert.deepEqual(writes,[]);
        await page.evaluate(() => {document.documentElement.style.fontSize="";});
        await page.setViewportSize({width:1280,height:800});
      } else {
        assert(!(await page.locator("body").textContent()).includes("PRIVATE_TEST"));
      }
      await inspect();
      await page.getByText("More", { exact: true }).click();
      await page.getByText("Log out", { exact: true }).click();
      await page.waitForURL(baseURL + "/");
      assert.equal(
        await page.evaluate(() => localStorage.getItem("sv_session")),
        null,
      );
    }
    await page.goto("/write");
    await status("Server reachable");
    await switchTestServer("disconnect", "down");
    await context.setOffline(true);
    await status("Browser offline");
    await page.goto("/");
    await page.getByRole("heading", {name: "Second Voice is offline"}).waitFor();
    await page.getByRole("link", {name: "Open offline writing"}).waitFor();
    assert.equal(new URL(page.url()).pathname, "/");
    const warm = Date.now();
    await page.goto("/board");
    await page.locator("#draft").waitFor();
    console.log("offline navigation ms", Date.now() - warm);
    console.log(await page.textContent("#status"), errors);
    await status("Browser offline");
    await page.reload();
    await status("Browser offline");
    assert.equal(
      await page.evaluate(async () => {
        try {
          await fetch("/board?_rsc=11", {
            headers: { RSC: "1", "Next-Router-Prefetch": "1" },
          });
          return true;
        } catch {
          return false;
        }
      }),
      false,
    );
    await page.evaluate(require("axe-core").source);
    await page.setViewportSize({ width: 320, height: 640 });
    const button = name => page.getByRole("button", {name, exact:true});
    const offlineRequests = [];
    const track = request => offlineRequests.push(request.url());
    page.on("request", track);
    await button("हिन्दी").press("Enter");
    await button("मदद कीजिए").press("Space");
    assert.equal(await page.inputValue("#draft"), "मदद कीजिए");
    assert(await button("नहीं").isDisabled());
    await page.locator("#show").press("Enter");
    assert.equal(await page.textContent("#message"), "मदद कीजिए");
    await page.locator("#dismiss").press("Enter");
    await button("English").click();
    await page.locator("#board summary").first().press("Enter");
    await button("I need water.").click();
    page.off("request", track);
    assert.deepEqual(offlineRequests, []);
    assert.equal(await page.inputValue("#draft"), "I need water.");
    await page.click("#clear");
    const message = "PRIVATE_TEST <img src=x> पानी";
    await page.fill("#draft", message);
    await page.locator("#show").press("Enter");
    assert.equal(await page.textContent("#message"), message);
    await page.locator("summary").filter({hasText:"Display settings"}).click();
    await page.click("#zoom");
    await page.click("#contrast");
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth),
      320,
    );
    const violations = await page.evaluate(async () =>
      (await axe.run()).violations.map((v) => v.id),
    );
    assert.deepEqual(violations, []);
    await page.click("#edit");
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),320);
    assert.deepEqual(await page.evaluate(async () => (await axe.run()).violations.map(v => v.id)), []);
    await inspect();
    let uploads = 0;
    page.on("request", (r) => {
      if (r.method() !== "GET" || r.url().includes("PRIVATE_TEST")) uploads++;
    });
    const reconnect = Date.now();
    await switchTestServer("connect", "up");
    await context.setOffline(false);
    await status("Server reachable");
    console.log("reconnect ms", Date.now() - reconnect);
    assert.equal(await page.inputValue("#draft"), message);
    assert.equal(uploads, 0);
    assert.equal(await page.locator("audio").count(), 0);
    await context.route("**/healthz", (r) => r.abort());
    await page.locator("summary").last().click();
    await page.click("#retry");
    await status("Server unreachable");
    assert.equal(await page.inputValue("#draft"), message);
    await context.unroute("**/healthz");
    let checks = 0;
    await context.route("**/healthz", async (route) => {
      const first = ++checks === 1;
      if (first) await new Promise((resolve) => setTimeout(resolve, 400));
      await route.fulfill({
        headers: { "Access-Control-Allow-Origin": baseURL },
        json: first
          ? { ok: false }
          : {
              ok: true,
              asr_provider: "local-whisper",
              asr_model_ready: true,
              asr_circuit_open: false,
            },
      });
    });
    await page.click("#retry");
    await page.click("#retry");
    await status("Server reachable");
    await page.waitForTimeout(500);
    assert.match(
      await page.textContent("#inference"),
      /Whisper ready.*untested/,
    );
    assert.equal(await page.inputValue("#draft"), message);
    await page.evaluate(async () => {
      const c = await caches.open((await caches.keys())[0]);
      await c.put("/write", new Response("corrupt"));
    });
    await page.goto("/write");
    await page.locator("#draft").waitFor();
    assert.equal(await page.inputValue("#draft"), "");
    await inspect();
    const other = await context.newPage();
    await other.goto("/write");
    await page.fill("#draft", "PRIVATE_TEST");
    await other.evaluate(() =>
      localStorage.setItem("sv_session", "expired-test"),
    );
    await page.waitForFunction(() => !document.querySelector("#draft").value);
    await other.evaluate(() => localStorage.removeItem("sv_session"));
    await other.close();
    await page.addInitScript(() => {
      Storage.prototype.setItem = () => {
        throw new DOMException("Quota", "QuotaExceededError");
      };
      Storage.prototype.getItem = () => {
        throw new DOMException("Disabled", "SecurityError");
      };
    });
    await page.reload();
    await page.locator("summary").filter({hasText:"Display settings"}).click();
    await page.click("#contrast");
    assert.match(await page.textContent("#storage"), /page only/);
    await page.fill("#draft", message);
    await page.click("#show");
    assert.equal(await page.textContent("#message"), message);
    assert.deepEqual(errors, []);
    console.log("PASS");
  } finally {
    for (const headers of accounts)
      await page.request.delete(api + "/account/data", { headers });
    await browser.close();
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
