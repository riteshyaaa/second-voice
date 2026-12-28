/* Local disposable API only. No microphone hardware or external providers. */
const assert = require("node:assert/strict");
const { randomUUID } = require("node:crypto");
const { chromium } = require(process.env.PLAYWRIGHT_CORE_PATH || "playwright-core");
const api = "http://localhost:18000/api/v1";
const front = "http://localhost:13000";

async function main() {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH,
    args: ["--mute-audio", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"],
  });
  const page = await browser.newPage({ baseURL: front, reducedMotion: "reduce", hasTouch: true });
  page.setDefaultTimeout(8000);
  const failures = [];
  const button = (name) => page.getByRole("button", { name, exact: true });
  const type = page.getByLabel("Type your sentence");
  const edit = page.getByLabel("Edit suggestion");
  const check = (result, name) => {
    if (!result) failures.push(name);
  };
  const audits = [];
  page.on("pageerror", (e) => failures.push("browser error " + e.name));
  async function audit(name) {
    if (!(await page.evaluate(() => !!window.axe)))
      await page.addScriptTag({ path: require.resolve("axe-core/axe.min.js") });
    const result = await page.evaluate(async () => {
      const r = await axe.run(document);
      return {
        violations: r.violations.map((v) => [v.id, v.impact, v.nodes.length, v.nodes[0].target]),
        incomplete: r.incomplete.map((v) => v.id),
      };
    });
    console.log(name, JSON.stringify(result));
    audits.push(result);
    for (const [id, impact] of result.violations)
      if (["serious", "critical"].includes(impact) || /aria|label|heading|name|contrast/.test(id))
        failures.push(name + " " + id);
  }
  async function sizes(name) {
    for (const [width, height] of [
      [320, 640],
      [375, 812],
      [768, 1024],
      [1280, 720],
      [812, 375],
    ]) {
      await page.setViewportSize({ width, height });
      const issues = await page.evaluate(() => {
        const controls = Array.from(
          document.querySelectorAll("button,summary,select,textarea,input:not([type=checkbox])"),
        );
        const bad = controls.filter((el) => {
          const r = el.getBoundingClientRect();
          return r.width && (r.left < -1 || r.right > innerWidth + 1 || r.height < 44 || r.width < 44);
        });
        return [
          document.documentElement.scrollWidth - innerWidth,
          ...bad.slice(0, 3).map((e) => e.tagName + "." + e.className),
        ];
      });
      check(issues[0] <= 1 && issues.length === 1, [name, width, issues]);
    }
  }
  let headers;
  try {
    // Inspect public navigation and examples before signing in. No speech output.
    const guest = await browser.newPage({ baseURL: front, viewport: { width: 360, height: 800 }, hasTouch: true });
    guest.setDefaultTimeout(8000);
    await guest.emulateMedia({ reducedMotion: "reduce" });
    await guest.goto("/");
    await guest.waitForFunction(() => document.documentElement.dataset.theme !== undefined);
    assert.equal(await guest.locator(".sound-field canvas").isVisible(), false);
    const shortcuts = guest.getByRole("navigation", { name: "Communication tools" });
    for (const [href, part, animation] of [
      ["/communicate", "path", "sv-waveform"],
      ["/write", "[data-caret]", "sv-caret"],
      ["/board", "path", "sv-grid"],
    ]) {
      const link = shortcuts.locator(`a[href="${href}"]`);
      const mark = link.locator("[data-mark]").locator(part).first();
      const motion = () => mark.evaluate(el => getComputedStyle(el).animationName);
      await link.hover();
      assert.equal(await motion(), "none");
      await guest.emulateMedia({ reducedMotion: "no-preference" });
      await link.hover();
      assert.equal(await motion(), animation);
      await guest.emulateMedia({ reducedMotion: "reduce" });
      assert.equal(await motion(), "none");
    }
    const walk = guest.locator("#how-it-works");
    for (const [step, sample] of [["Review the wording", "Example edit"], ["Choose how to share", "shown on screen"], ["Start with your words", "Example transcript"]]) {
      await walk.getByRole("button", { name: new RegExp(step) }).tap();
      assert.ok((await walk.locator("#illustration").innerText()).includes(sample));
    }
    await guest.evaluate(() => document.fonts.ready);
    for (const width of [320, 390, 1024, 1440]) {
      await guest.setViewportSize({ width, height: 800 });
      const height = () => walk.evaluate(el => el.offsetHeight);
      const initial = await height();
      await walk.getByRole("button", { name: "Review words" }).press("Enter");
      await guest.waitForFunction(() => document.activeElement?.getAttribute("aria-pressed") === "true");
      await walk.getByRole("button", { name: /^coffee$/i }).tap();
      assert.equal(await height(), initial, "Editing moved the page at " + width);
      await walk.getByRole("button", { name: "Show message" }).tap();
      assert.match(await walk.locator("#illustration").innerText(), /Could I have some coffee/i);
      assert.equal(await height(), initial, "Display moved the page at " + width);
      await walk.getByRole("button", { name: "Start again" }).tap();
      assert.match(await walk.locator("#illustration").innerText(), /some water/);
    }
    // A quick second click during the entrance animation must keep the example in view.
    await walk.locator("#illustration").evaluate(el => el.scrollIntoView({ block: "center", behavior: "instant" }));
    await guest.emulateMedia({ reducedMotion: "no-preference" });
    const top = await guest.evaluate(() => scrollY);
    for (const name of ["Review words", "Coffee", "Show message", "Start again"]) {
      await walk.getByRole("button", { name, exact: true }).click();
      assert.equal(await guest.evaluate(() => scrollY), top, "Unexpected scroll at " + name);
    }
    await guest.emulateMedia({ reducedMotion: "reduce" });
    await guest.setViewportSize({ width: 360, height: 800 });
    const menu = guest.getByRole("button", { name: "Menu" });
    await menu.tap();
    await guest.keyboard.press("Escape");
    assert.equal(await menu.getAttribute("aria-expanded"), "false");
    assert.ok(await menu.evaluate(el => document.activeElement === el));
    await menu.tap();
    await guest.locator("header").getByRole("link", { name: "Demo", exact: true }).tap();
    await guest.waitForURL(/#interactive-demo$/);
    const play = guest.getByRole("button", { name: "Play example" });
    const confirm = guest.getByLabel("Confirm this example");
    for (const [label, key] of [["English","english"], ["Hindi","hindi"], ["Hinglish","hinglish"], ["Bilingual","hero"]]) {
      await guest.getByRole("button", { name: label, exact: true }).tap();
      assert.ok(await play.isDisabled());
      assert.ok(!await confirm.isChecked());
      const response = await guest.request.get(api + "/speech/examples/" + key);
      assert.equal(await guest.locator("#sample-wording").innerText(), (await response.json()).confirmed_text);
      await confirm.check();
      assert.ok(await play.isEnabled());
    }
    await guest.locator("main summary").first().press("Enter");
    for (const width of [320, 360, 390, 768, 1024, 1440, 1920]) {
      await guest.setViewportSize({ width, height: 800 });
      assert.ok(await guest.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "Overview " + width);
    }
    const publicHeader = guest.locator("header");
    await publicHeader.getByRole("link", { name: "How it works" }).click();
    await guest.waitForFunction(() =>
      document.querySelector("header a[aria-current=location]")?.hash === "#how-it-works");
    await publicHeader.getByRole("link", { name: "Log in" }).click();
    const secret = guest.getByLabel("Password", { exact: true });
    await secret.fill("example");
    await guest.getByRole("button", { name: "Show characters" }).click();
    assert.equal(await secret.getAttribute("type"), "text");
    await guest.getByRole("button", { name: "Hide characters" }).click();
    assert.equal(await secret.getAttribute("type"), "password");
    for (const width of [320, 390, 995, 1024, 1110, 1440]) {
      await guest.setViewportSize({ width, height: 800 });
      assert.ok(await guest.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "Login " + width);
    }
    await guest.close();

    const account = await page.request.post(api + "/auth/register", {
      data: { email: randomUUID() + "@example.com", password: randomUUID() },
    });
    const token = (await account.json()).access_token;
    await page.context().addCookies([{ name: "sv_dev", value: token, url: "http://localhost:18000", httpOnly: true, sameSite: "Strict" }]);
    const marker = require("node:crypto").createHash("sha256").update(token).digest("hex");
    assert.ok(token);
    headers = { Authorization: "Bearer " + token };
    const session = await page.request.post(api + "/audio/sessions", {
      headers,
      data: { title: "Accessibility fixture" },
    });
    const route = "/communicate/" + (await session.json()).id;
    await page.context().addInitScript((t) => {
      if (
        location.origin === "http://localhost:13000" &&
        !localStorage.getItem("sv_session") &&
        !sessionStorage.getItem("initialized")
      ) {
        localStorage.setItem("sv_session", t);
        sessionStorage.setItem("initialized", "1");
      }
    }, marker);
    await page.goto(route);
    await type.waitFor({state:"attached"});
    console.log(
      "Chrome",
      browser.version(),
      "workspace",
      await page.evaluate(() => {
        const scripts = performance.getEntriesByType("resource").filter((e) => e.name.includes(".js"));
        return {
          readyMs: Math.round(performance.now()),
          scripts: scripts.length,
          jsTransfer: scripts.reduce((n, e) => n + e.transferSize, 0),
          decodedJS: scripts.reduce((n, e) => n + e.decodedBodySize, 0),
        };
      }),
    );
    await page.keyboard.press("Tab");
    assert.equal(await page.evaluate(() => document.activeElement.className), "skip");
    await page.keyboard.press("Enter");
    await page.keyboard.press("Tab");
    assert.ok(await page.evaluate(() => getComputedStyle(document.activeElement).outlineStyle === "solid"));
    await sizes("workspace");
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.getByText("Type your sentence", {exact:true}).click();
    await page.getByRole("button", {name:"Language and recording settings", exact:true}).click();
    await page.getByText("Writing and speech preferences").click();
    await page.getByText("Recording options and permissions").click();
    await sizes("expanded default");
    await page.getByText("Recording options and permissions").click();
    await page.evaluate(() => {
      window.mic = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
      navigator.mediaDevices.getUserMedia = async () => {
        throw new DOMException("private test reason", "NotAllowedError");
      };
    });
    await button("Start batch recording").click();
    await page.getByText(/Microphone unavailable/).waitFor();
    assert.ok(!(await page.locator("body").innerText()).includes("private test reason"));
    await page.evaluate(() => {
      navigator.mediaDevices.getUserMedia = window.mic;
    });
    assert.equal(await page.evaluate(() => getComputedStyle(document.querySelector("main")).animationName), "none");
    await audit("workspace");
    const text = "मुझे पानी चाहिए · Mujhe paani chahiye <b>water</b>";
    await type.fill(text);
    await page.keyboard.press("Tab");
    await page.keyboard.press("Space");
    await page.getByText(text, { exact: true }).first().waitFor();
    assert.equal(await page.locator("main b").count(), 0);
    await page.keyboard.press("Tab");
    await page.keyboard.press("Enter");
    await edit.waitFor();
    await sizes("review");
    await audit("review");
    await button("Keep original").press("Enter");
    assert.equal(await edit.inputValue(), text);
    await edit.fill("Please bring water");
    await button("Confirm my edit").press("Enter");
    await button("Speak confirmed text").waitFor();
    await audit("confirmed");
    await edit.focus();
    await page.keyboard.press("Control+a");
    await page.keyboard.type("New wording");
    assert.equal(await edit.inputValue(), "New wording");
    assert.ok(await edit.evaluate((el) => document.activeElement === el));
    assert.ok(await button("Speak (locked until confirmed)").isDisabled());
    await button("Refresh review").press("Enter");
    await page.waitForFunction(
      () =>
        document.querySelector("textarea[aria-label='Edit suggestion']")?.value === "New wording" ||
        [...document.querySelectorAll("textarea")].some((t) => t.value === "New wording" && !t.matches(":disabled")),
    );
    await button("Confirm my edit").click();
    await button("Speak confirmed text").waitFor();
    await button("Start batch recording").press("Enter");
    await button("Pause recording").press("Space");
    await button("Resume recording").waitFor();
    await audit("paused");
    await button("Resume recording").press("Enter");
    await button("Cancel recording").press("Enter");
    await button("Start live recording").tap();
    await button("Pause").click();
    await page.waitForTimeout(4200);
    await button("Resume").click();
    await button("Cancel live recording").click();
    await page.getByText(/Live recording cancelled/).waitFor();
    await page.route("**/transcription/manual?*", (r) => r.abort());
    await type.fill("Please wait.");
    await button("Understand").click();
    await page.getByText(/Cannot submit text/).waitFor();
    await button("Show message").tap();
    assert.ok(await page.evaluate(() => !Object.values(localStorage).some((v) => v.includes("Please wait."))));
    await page.locator("p.message").first().waitFor();
    const authored = page.waitForResponse((r) => r.url().endsWith("/speech/authored"));
    await button("Confirm and speak typed words").press("Enter");
    assert.equal((await (await authored).json()).confirmed_text, "Please wait.");
    await button("Stop typed speech").click();
    await page.unroute("**/transcription/manual?*");
    // Feed synthetic ASR events with an owner-scoped manual fixture for downstream review.
    const seed = await page.request.post(
      api + "/transcription/manual?session_id=" + route.split("/").pop() + "&language=en",
      { headers, data: { typed_text: "Please wait." } },
    );
    const fixture = {
      ...(await seed.json()),
      text_original: "Please wait.",
      provider: "Test fixture",
      model_version: "fixture",
      fallback: false,
    };
    assert.ok(fixture.transcript_id);
    await page.route("**/transcription/file?*", (r) => r.fulfill({ json: fixture }));
    await button("Start batch recording").click();
    await button("Stop recording").waitFor();
    await page.waitForTimeout(800);
    await button("Stop recording").click();
    await edit.waitFor();
    await page.getByText("Original final transcript").waitFor();
    const simulated = [];
    await page.routeWebSocket("**/stream", (ws) => {
      simulated.push("connected");
      let seq = 0;
      const send = (data) =>
        ws.send(JSON.stringify({ v: 1, event_seq: ++seq, session_id: "fixture", generation: "test", ...data }));
      ws.onMessage((raw) => {
        const event = JSON.parse(raw);
        if (event.type === "start" || event.type === "finalize") simulated.push(event.type);
        if (event.type === "start") send({ type: "provisional_transcript", text: "May change" });
        if (event.type === "finalize")
          send({
            type: "final_transcript",
            text: "Please wait.",
            language: "en",
            transcript_id: fixture.transcript_id,
            provider: "Test fixture",
          });
      });
      send({ type: "session_ready" });
    });
    // Install the mock before the document creates any sockets. Keep the
    // real pause/cancel path above separate from synthetic recognition.
    await page.goto(route);
    await type.waitFor({state:"attached"});
    await button("Start live recording").click();
    try {
      await page.getByText("May change", { exact: true }).waitFor();
    } finally {
      console.log("synthetic socket lifecycle", simulated);
    }
    assert.ok(await button("Speak (locked until confirmed)").isDisabled());
    assert.equal(await page.locator("[role=status]").filter({ hasText: "May change" }).count(), 0);
    await button("Finish and review").click();
    await edit.waitFor();
    assert.equal(await page.getByText("May change", { exact: true }).count(), 0);
    await page.goto("/settings");
    await page.getByLabel("Text size").waitFor();
    await sizes("settings");
    await audit("settings");
    const open = button("View onboarding preview");
    await open.press("Enter");
    await page.getByRole("dialog").waitFor();
    await sizes("dialog");
    await audit("dialog");
    await page.keyboard.press("Tab");
    assert.ok(await page.evaluate(() => !!document.activeElement.closest("dialog")));
    await page.keyboard.press("Escape");
    assert.ok(await open.evaluate((el) => el === document.activeElement));
    await page.getByRole("combobox", { name: "Appearance" }).selectOption("dark");
    await audit("dark settings");
    await page.getByLabel("Simple communication mode").check();
    for (const change of [
      () => page.getByLabel("Text size").selectOption("2"),
      () => page.getByRole("checkbox", { name: /High contrast/ }).click(),
      () => page.getByRole("checkbox", { name: /Reduce motion/ }).click(),
    ]) {
      const [saved] = await Promise.all([
        page.waitForResponse((r) => r.url().endsWith("/preferences") && r.request().method() === "PATCH", {
          timeout: 10000,
        }),
        change(),
      ]);
      assert.ok(saved.ok());
    }
    await page.goto(route);
    await type.waitFor({state:"attached"});
    await page.waitForFunction(() => document.documentElement.classList.contains("reduced-motion"));
    assert.equal(await button("Simple mode").getAttribute("aria-pressed"), "true");
    assert.equal(await page.evaluate(() => getComputedStyle(document.documentElement).fontSize), "32px");
    await sizes("200% simple");
    await audit("high contrast");
    await page.getByRole("button", {name:"Language and recording settings", exact:true}).click();
    await page.getByText("Writing and speech preferences").click();
    await page.getByText("Recording options and permissions").click();
    await page.getByText("Voice and speed").click();
    await sizes("expanded 200%");
    await audit("expanded");
    await page.emulateMedia({ forcedColors: "active" });
    await sizes("forced colors");
    await page.emulateMedia({ forcedColors: "none" });
    await page.request.patch(api + "/preferences", { headers, data: { font_scale: 1, high_contrast: false } });
    for (const path of [
      "board",
      "onboarding",
      "learn",
      "calibration",
      "vocabulary",
      "history",
      "login",
      "register",
      "",
    ]) {
      await page.goto("/" + path);
      await page.locator("h1").first().waitFor();
      await page.waitForTimeout(250);
      await sizes(path);
      await audit(path || "home");
    }
    await page.evaluate(() => localStorage.setItem("sv_session", "expired-fixture"));
    await page.goto(route);
    await page.getByText(/Your session expired/).waitFor();
    console.log(JSON.stringify(failures));
    assert.deepEqual(failures, []);
    console.log("PASS", audits.length, "axe scans, keyboard, reflow and recovery");
  } finally {
    if (headers) assert.ok((await page.request.delete(api + "/account/data", { headers })).ok());
    await browser.close();
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
