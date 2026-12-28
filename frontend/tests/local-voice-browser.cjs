// Disposable localhost DB, real local ASR, synthetic Chrome input. No external requests.
const { before, after, test } = require("node:test");
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const { once } = require("node:events");
const { randomUUID } = require("node:crypto");
const { mkdtempSync, rmSync } = require("node:fs");
const { tmpdir } = require("node:os");
const path = require("node:path");
const { setTimeout: delay } = require("node:timers/promises");
const { chromium } = require(process.env.PLAYWRIGHT_CORE_PATH || "playwright-core");

const root = path.resolve(__dirname, "../..");
const web = "http://localhost:13000";
const api = "http://localhost:18000/api/v1";
const dir = mkdtempSync(path.join(tmpdir(), "sv-voice-"));
let server, browser, page, headers, route;
const button = name => page.getByRole("button", { name, exact: true });
const edit = () => page.getByLabel("Edit suggestion");
const post = async (url, data) => {
  const res = await page.request.post(api + url, { data, headers });
  assert.equal(res.status(), 200, url);
  return res.json();
};

before(async () => {
  server = spawn(process.env.SV_PYTHON, ["backend/scripts/local_voice.py", "--stop-on-eof",
    "--api-port", "18000", "--web-port", "13000", "--data-dir", dir, "--built", process.env.SV_FRONT],
    { cwd: root, stdio: ["pipe", "inherit", "inherit"] });
  let ready = false;
  for (let i = 0; i < 90; ++i) {
    assert.equal(server.exitCode, null, "Launcher stopped");
    await delay(400);
    try {
      if ((await fetch("http://127.0.0.1:18000/readyz")).ok &&
          (await fetch("http://127.0.0.1:13000/login")).ok) { ready = true; break; }
    } catch {}
  }
  assert.ok(ready);
  browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH,
    args: ["--mute-audio", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
      "--use-file-for-fake-audio-capture=" + process.env.SV_CHECK_AUDIO + "%noloop"] });
  page = await browser.newPage({ baseURL: web, reducedMotion: "reduce" });
  page.setDefaultTimeout(15000);
  page.on("pageerror", e => console.error(e.name));
  page.on("response", r => { if (r.status() >= 400) console.error(r.status(), new URL(r.url()).pathname); });
  headers = { "X-SV-Browser": "1", Origin: web };
  const account = await post("/auth/register", { email: randomUUID() + "@example.com", password: randomUUID() });
  assert.equal(account.token_type, "session");
  headers["X-SV-Session"] = account.access_token;
  await page.addInitScript(marker => {
    if (location.origin === "http://localhost:13000") localStorage.setItem("sv_session", marker);
  }, account.access_token);
  route = "/communicate/" + (await post("/audio/sessions", { title: "Voice test" })).id;
});
after(async () => {
  await browser?.close();
  if (server && server.exitCode === null) {
    const stopped = once(server, "exit");
    server.stdin.end();
    await stopped;
  }
  rmSync(dir, { recursive: true, force: true });
});

test("Inline speech progress supports keyboard and pointer cancellation", async () => {
  await page.goto(route);
  await page.getByText("Type your sentence", {exact:true}).click();
  const sentence = page.getByLabel("Type your sentence");
  await sentence.fill("Please wait");
  for (const [pathName, step] of [["transcription/manual", /Preparing text/], ["reconstruction", /Understanding/]]) {
    const url = api + "/" + pathName + "*";
    let resume;
    const gate = new Promise(resolve => { resume = resolve; });
    const hold = async request => {
      await gate;
      await request.abort().catch(() => {});
    };
    await page.route(url, hold);
    try {
      await button("Understand").click();
      const progress = page.getByRole("region", {name:step});
      await progress.waitFor();
      const stop = progress.getByRole("button", {name:"Stop waiting"});
      assert.ok(await stop.evaluate(el => document.activeElement === el));
      assert.equal(await page.locator("dialog[open]").count(), 0);
      const ray = progress.locator(".spectrum line").first();
      const before = await ray.getAttribute("y2");
      await delay(140);
      assert.equal(await ray.getAttribute("y2"), before);
      if (pathName === "reconstruction") {
        await page.emulateMedia({reducedMotion:"no-preference"});
        await page.waitForFunction(y => document.querySelector(".spectrum line")?.getAttribute("y2") !== y, before);
        for (const width of [1440, 768, 390, 360, 320]) {
          await page.setViewportSize({width,height:844});
          if (width === 320) await page.evaluate(() => {
            document.documentElement.style.setProperty("--font-scale", "2");
            document.documentElement.classList.add("scaled-text");
          });
          await stop.scrollIntoViewIfNeeded();
          assert.ok(await progress.evaluate(el => {
            const ring = el.querySelector(".spectrum").getBoundingClientRect();
            const button = el.querySelector("button").getBoundingClientRect();
            const label = document.createRange();
            label.selectNodeContents(el.querySelector("button").lastChild);
            return Math.abs(ring.width - ring.height) < 2 && Math.abs(button.x + button.width/2 - ring.x - ring.width/2) < 3
              && Math.abs(button.y + button.height/2 - ring.y - ring.height/2) < ring.height/5
              && label.getClientRects().length <= 2
              && document.documentElement.scrollWidth <= innerWidth;
          }));
          if (process.env.SV_SCREEN_DIR)
            await page.screenshot({path:path.join(process.env.SV_SCREEN_DIR,"spectrum-"+width+".png")});
        }
        await stop.click();
        await page.evaluate(() => {
          document.documentElement.style.removeProperty("--font-scale");
          document.documentElement.classList.remove("scaled-text");
        });
      } else await page.keyboard.press("Escape");
      await progress.waitFor({state:"detached"});
      assert.equal(await sentence.inputValue(), "Please wait");
      assert.ok(await button("Speak (locked until confirmed)").isDisabled());
    } finally {
      resume();
      await page.unroute(url, hold);
      await page.emulateMedia({reducedMotion:"reduce"});
      await page.setViewportSize({width:1280,height:720});
    }
  }
});

test("A saved shorthand stays optional and editing never unlocks speech", async () => {
  await post("/personalization/corrections", { original_text: "wa", corrected_text: "Please bring some water", confirmed: true });
  await page.goto(route);
  const writing = page.locator("summary").filter({hasText:"Type your sentence"});
  const sentence = page.getByLabel("Type your sentence");
  const settings = button("Language and recording settings");
  await writing.waitFor();
  assert.ok(await sentence.isHidden());
  assert.ok(await button("Understand").isHidden());
  assert.ok(await button("Show message").isHidden());
  assert.ok(await page.locator("#record-settings").isHidden());
  await settings.press("Enter");
  await page.getByRole("group", {name:"Language you will speak"}).waitFor();
  await settings.click();
  assert.ok(await page.locator("#record-settings").isHidden());
  await writing.press("Enter");
  await sentence.fill("Wa.");
  await writing.click();
  assert.ok(await sentence.isHidden());
  await writing.press("Enter");
  assert.equal(await sentence.inputValue(), "Wa.");
  await button("Understand").press("Enter");
  const use = button(/Use saved correction/);
  await use.waitFor();
  assert.equal(await edit().inputValue(), "Wa.");
  await use.press("Enter");
  assert.equal(await edit().inputValue(), "Please bring some water");
  assert.ok(await button("Speak (locked until confirmed)").isDisabled());
});

test("Clarification preserves edits and confirmation binds history and device payload", async () => {
  for (const word of ["home", "there"]) await post("/personalization/corrections",
    { original_text: "here", corrected_text: word, confirmed: true });
  await page.goto(route);
  await page.getByText("Type your sentence", {exact:true}).click();
  await page.getByLabel("Type your sentence").fill("I am here");
  await button("Understand").press("Enter");
  await edit().fill("Please wait, I am here.");
  assert.ok(await button("Confirm my edit").isDisabled());
  await button("there").press("Enter");
  await button("Use this edit").waitFor();
  assert.equal(await edit().inputValue(), "Please wait, I am here.");
  assert.ok(await button("Confirm my edit").isDisabled());
  await page.getByText("Speech and suggestion models", {exact:true}).press("Enter");
  const selector = page.getByLabel("Speech recognition model");
  await selector.waitFor();
  assert.equal(await selector.inputValue(), "local-whisper");
  assert.equal(await page.getByRole("combobox", {name: "Suggestion model", exact:true}).inputValue(), "local-rules");
  assert.ok(await page.getByLabel(/Adjust quiet audio/).isChecked());
  assert.ok(await selector.locator('option[value="sarvam"]').evaluate(option => option.disabled));
  for (const [name, width] of [["mobile", 390], ["desktop", 1366]]) {
    await page.setViewportSize({ width, height: 850 });
    await page.evaluate(() => document.fonts.ready);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.screenshot({ fullPage: true, path: path.join(dir, name + ".png") });
    if (process.env.SV_SCREEN_DIR) await page.screenshot({ fullPage: true,
      path: path.join(process.env.SV_SCREEN_DIR, name + ".png") });
  }
  await button("Use this edit").press("Enter");
  const expected = "Please wait, I am there.";
  assert.equal(await edit().inputValue(), expected);
  const result = page.waitForResponse(api + "/confirmation");
  await button("Confirm my edit").press("Enter");
  const approved = await (await result).json();
  await button("Speak confirmed text").waitFor();
  assert.ok(approved.approved_message_id);
  // Observe the browser handoff without making the host speak. Headless
  // Chrome may have no installed voices. This is not an audible speech test.
  await page.evaluate(() => {
    const synth = window.speechSynthesis;
    Object.defineProperty(synth, "getVoices", { value: () => [
      { localService: true, lang: "en-US", name: "Test English", default: true },
    ] });
    window.SpeechSynthesisUtterance = class { constructor(text) { this.text = text; } };
    synth.speak = u => { window.spoken = u.text; u.onstart(); u.onend(); };
  });
  const playback = page.waitForResponse(api + "/speech/synthesize");
  await button("Speak confirmed text").click();
  const speech = await (await playback).json();
  assert.equal(speech.confirmed_text, expected);
  await page.waitForFunction(words => window.spoken === words, expected);
  await page.goto("/history");
  await page.getByRole("region", { name: "Confirmed messages" }).getByText(expected).waitFor();
});

if (process.env.SV_TEST_LOCAL_HINDI === "1") test("Confirmed Hindi plays through the local WAV engine", async () => {
  await page.goto(route);
  const settings = page.getByText("Writing and speech preferences", {exact:true});
  await settings.waitFor({state:"attached"});
  if (!await settings.isVisible()) await page.getByRole("button", {name:"Language and recording settings", exact:true}).click();
  await settings.click();
  await page.getByLabel("Language for confirmed speech").selectOption("hi");
  await page.getByText(/Priyamvada reads/).waitFor();
  const words = "मुझे पानी चाहिए।";
  await page.getByText("Type your sentence", {exact:true}).click();
  await page.getByLabel("Type your sentence").fill(words);
  await button("Understand").click();
  await edit().fill(words);
  await button("Confirm my edit").click();
  const speak = button("Speak confirmed text");
  await speak.waitFor();
  const result = page.waitForResponse(api + "/speech/synthesize");
  await speak.click();
  const response = await result;
  assert.equal(response.status(), 200);
  const audio = await response.json();
  assert.equal(audio.confirmed_text, words);
  assert.equal(audio.provider, "local-piper");
  const wav = Buffer.from(audio.audio_url.split(",")[1], "base64");
  assert.equal(wav.toString("ascii",0,4), "RIFF");
  assert.ok(wav.length > 8000 && wav.subarray(44).some(b => b));
  await page.getByText(/Speech — Completed/).first().waitFor();
  await page.getByLabel("Language for confirmed speech").selectOption("en");
});

test("Chrome capture reaches local CPU recognition, replay consent and revocation", async () => {
  await page.goto(route);
  const options = page.getByText("Recording options and permissions", {exact:true});
  await options.waitFor({state: "attached"});
  if (!await options.isVisible()) await page.getByRole("button", {name:"Language and recording settings", exact:true}).click();
  await options.click();
  await page.getByLabel(/Keep my next recording/).check();
  await button("Start batch recording").click();
  await button("Stop recording").waitFor();
  await delay(3200);
  const result = page.waitForResponse(api + "/transcription", { timeout: 95000 });
  await button("Stop recording").click();
  await page.getByRole("region", {name:/Transcribing/}).waitFor();
  const response = await result;
  assert.equal(response.status(), 200);
  const data = await response.json();
  assert.equal(data.provider, "local-whisper");
  const request = response.request().postDataJSON();
  assert.equal(request.asr_provider, "local-whisper");
  assert.equal(request.enhance_audio, true);
  assert.equal(request.allow_external_processing, false);
  assert.notEqual(data.processing.reason, "disabled");
  assert.match(data.text_original, /water/i);
  await edit().waitFor();
  const replay = button("Load original recording");
  await replay.waitFor();
  const fetched = page.waitForResponse(r => /\/audio\/sessions\/\d+\/audio\/\d+$/.test(r.url()));
  await replay.click();
  const original = await fetched;
  assert.equal(original.status(), 200);
  assert.ok((await original.body()).length > 44);
  await button(/Revoke storage for recording/).click();
  await button(/Revoke storage for recording/).waitFor({ state: "detached" });
  assert.equal((await page.request.get(original.url(), { headers })).status(), 410);
  const detail = await (await page.request.get(api + "/sessions/" + route.split("/").pop(), { headers })).json();
  assert.deepEqual(detail.stored_audio, []);
});

test("Live request-only audio finalizes into editable local evidence", async () => {
  await page.goto(route);
  await button("Start live recording").click();
  await button("Finish and review").waitFor();
  await delay(3200);
  await button("Finish and review").click();
  await page.getByRole("region", {name:/Transcribing/}).waitFor();
  await edit().waitFor({ timeout: 95000 });
  assert.match(await edit().inputValue(), /water/i);
  assert.ok(await button("Speak (locked until confirmed)").isDisabled());
  const detail = await (await page.request.get(api + "/sessions/" + route.split("/").pop(), { headers })).json();
  assert.deepEqual(detail.stored_audio, []);
  assert.equal(detail.items.at(-1).provider, "local-whisper");
  assert.notEqual(detail.items.at(-1).evidence.processing.reason, "disabled");
});
