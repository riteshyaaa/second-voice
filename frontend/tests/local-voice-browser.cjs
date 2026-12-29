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

test("Workspace appearance follows settings and leaves the landing page light", async () => {
  const waitScheme = mode => page.waitForFunction(
    mode => getComputedStyle(document.documentElement).colorScheme === mode, mode);
  const appearance = page.getByRole("combobox", { name: /Appearance/ });

  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("/settings");
  await appearance.selectOption("dark");
  await waitScheme("dark");
  assert.equal(await page.evaluate(() => localStorage.getItem("sv_display_theme")), "dark");
  if (process.env.SV_SCREEN_DIR) {
    await page.screenshot({ path: path.join(process.env.SV_SCREEN_DIR, "dark-settings.png") });
  }
  await page.goto(route);
  await waitScheme("dark");
  for (const width of [1366, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.locator(".record-main:enabled").waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.match(await button("Start recording").evaluate(el => getComputedStyle(el).backgroundImage), /linear-gradient/);
    if (process.env.SV_SCREEN_DIR) {
      await page.screenshot({ path: path.join(process.env.SV_SCREEN_DIR, `dark-workshop-${width}.png`) });
    }
  }
  await page.getByText("Type your sentence", { exact: true }).click();
  await page.getByLabel("Type your sentence").fill("Please bring me some water.");
  await button("Understand").click();
  await edit().waitFor();
  if (process.env.SV_SCREEN_DIR) {
    await page.screenshot({ path: path.join(process.env.SV_SCREEN_DIR, "dark-review.png"), fullPage: true });
  }
  for (const path of ["/board", "/history", "/vocabulary", "/learn", "/calibration", "/onboarding"]) {
    await page.goto(path);
    await waitScheme("dark");
  }

  await page.goto("/settings");
  await appearance.selectOption("system");
  await waitScheme("light");
  await page.emulateMedia({ colorScheme: "dark" });
  await waitScheme("dark");
  await page.goto("/?view=overview");
  await page.waitForFunction(() => document.documentElement.dataset.theme === "light");
  await waitScheme("light");
  assert.equal(await page.locator("main").evaluate(el => getComputedStyle(el).backgroundColor), "rgb(255, 255, 255)");
  assert.equal(await page.evaluate(() => localStorage.getItem("sv_display_theme")), "system");

  await page.goto("/settings");
  await waitScheme("dark");
  await appearance.selectOption("light");
  await waitScheme("light");
  await page.emulateMedia({ colorScheme: "light" });
  await page.setViewportSize({ width: 1366, height: 900 });
});

test("Workspace navigation exposes logout directly at desktop and phone widths", async () => {
  await page.goto(route);
  const main = page.getByRole("navigation", { name: "Main", exact: true });
  const logout = main.getByRole("button", { name: "Log out", exact: true });
  for (const width of [1366, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await logout.waitFor();
    assert.equal(await main.getByRole("button", { name: "More", exact: true }).count(), 0);
    assert.equal(await main.getByRole("button", { name: "Stop speech audio" }).count(), 0);
    assert.ok(await main.getByRole("link", { name: "Vocabulary", exact: true }).isVisible());
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    if (width === 1366) {
      const box = await logout.boundingBox();
      assert.ok(box && box.x < 252 && box.y + box.height > 830);
    }
  }
  await page.setViewportSize({ width: 1366, height: 900 });
});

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
      "--use-file-for-fake-audio-capture=" + (process.env.SV_COMMAND_AUDIO || process.env.SV_CHECK_AUDIO) + "%noloop"] });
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
      assert.equal(await button("Speak confirmed text").count(), 0);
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
  await button("Start recording").waitFor();
  for (const [name, width] of [["mobile",390],["desktop",1366]]) {
    await page.setViewportSize({width,height:900});
    await page.evaluate(() => document.fonts.ready);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.ok(await page.locator(".compose").evaluate(el => el.clientWidth > el.closest(".studio-layout").clientWidth * .9));
    if (process.env.SV_SCREEN_DIR) await page.screenshot({fullPage:true,path:path.join(process.env.SV_SCREEN_DIR,"idle-"+name+".png")});
  }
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
  assert.equal(await button("Speak confirmed text").count(), 0);
});

test("A word edit targets one occurrence, keeps punctuation and measures through confirmation", async () => {
  await page.goto(route);
  await page.getByText("Type your sentence", {exact:true}).click();
  await page.getByLabel("Type your sentence").fill("चाय, चाय please.");
  await button("Understand").click();
  await button(/Edit word 2, चाय/).click();
  await page.getByLabel("Replacement for word 2").fill("पानी");
  await button("Replace word").click();
  assert.equal(await edit().inputValue(), "चाय, पानी please.");
  assert.equal(await button("Speak confirmed text").count(), 0);
  await button("Save changes").click();
  await button("Save to vocabulary").click();
  await button("Saved to vocabulary").waitFor();
  await page.getByText("Review time and edits").click();
  await page.getByText(/Editing method · word. Word edits · 1/).waitFor();
});

test("Clarification preserves edits and confirmation binds history and device payload", async () => {
  for (const word of ["home", "there"]) await post("/personalization/corrections",
    { original_text: "here", corrected_text: word, confirmed: true });
  await page.goto(route);
  await page.getByText("Type your sentence", {exact:true}).click();
  await page.getByLabel("Type your sentence").fill("I am here");
  await button("Understand").press("Enter");
  await edit().fill("Please wait, I am here.");
  assert.ok(await button("Save changes").isDisabled());
  await button(/Edit word 5, here, check reading/).press("Enter");
  await button("Preview “there”").press("Enter");
  await button("Use this edit").waitFor();
  assert.equal(await edit().inputValue(), "Please wait, I am here.");
  assert.ok(await button("Save changes").isDisabled());
  await button("Record or type again").click();
  await page.getByText("Speech and suggestion models", {exact:true}).press("Enter");
  const selector = page.getByLabel("Speech recognition model");
  await selector.waitFor();
  assert.equal(await selector.inputValue(), "local-whisper");
  assert.equal(await page.getByRole("combobox", {name: "Suggestion model", exact:true}).inputValue(), "local-rules");
  assert.ok(await page.getByLabel(/Adjust quiet audio/).isChecked());
  assert.ok(await selector.locator('option[value="sarvam"]').evaluate(option => option.disabled));
  await button("Hide recording options").click();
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
  await button("Save changes").press("Enter");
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
  await page.getByLabel("Speech recognition model").locator('option[value="local-whisper"]').waitFor({state:"attached"});
  const settings = button("Language and recording settings");
  await settings.press("Enter");
  const language = page.getByLabel("Language for confirmed speech");
  await language.waitFor();
  assert.equal(await settings.getAttribute("aria-expanded"), "true");
  await language.selectOption("hi");
  assert.equal(await language.inputValue(), "hi");
  await settings.press("Enter");

  const words = "मुझे पानी चाहिए।";
  await page.getByText("Type your sentence", {exact:true}).click();
  await page.getByLabel("Type your sentence").fill(words);
  await button("Understand").click();
  await edit().fill(words);
  await button(/^(Save changes|Accept suggestion)$/).click();
  const speak = button("Speak confirmed text");
  await speak.waitFor();
  await page.getByText(/Priyamvada reads/).waitFor();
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
  await button("New message").click();
  assert.equal(await button("Speak confirmed text").count(), 0);
  await settings.press("Enter");
  await language.selectOption("en");
  assert.equal(await language.inputValue(), "en");
});

test("Chrome capture reaches local CPU recognition, replay consent and revocation", async () => {
  await page.goto(route);
  const options = page.getByText("Recording options and permissions", {exact:true});
  await options.waitFor({state: "attached"});
  if (!await options.isVisible()) await page.getByRole("button", {name:"Language and recording settings", exact:true}).click();
  await options.click();
  await page.getByLabel(/Keep my next recording/).check();
  await button("Start recording").click();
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
  await checkReplayDuration();
  await button(/Revoke storage for recording/).click();
  await button(/Revoke storage for recording/).waitFor({ state: "detached" });
  assert.equal((await page.request.get(original.url(), { headers })).status(), 410);
  const detail = await (await page.request.get(api + "/sessions/" + route.split("/").pop(), { headers })).json();
  assert.deepEqual(detail.stored_audio, []);
});

test("Workshop navigation keeps capture, recognition, replay and edits in this tab", async () => {
  await page.goto(route);
  const main = page.getByRole("navigation", { name: "Main", exact: true });
  const go = name => main.getByRole("link", { name, exact: true }).click();
  const bar = page.getByRole("complementary", { name: "Communicate activity" });
  await button("Start recording").click();
  await button("Stop recording").waitFor();
  await go("Calibration");
  await bar.getByText("Recording", { exact: true }).waitFor();
  assert.ok(await button("Record phrase").isDisabled());
  await delay(3200);
  await bar.getByRole("button", { name: "Stop recording" }).click();
  await go("Vocabulary");
  await bar.getByText("Ready to review").waitFor({ timeout: 95000 });
  assert.equal(await edit().count(), 0);
  await go("Communicate");
  await edit().waitFor();
  assert.equal(new URL(page.url()).pathname, route);
  assert.match(await edit().inputValue(), /water/i);
  await edit().fill("Please bring water.");
  await go("Settings");
  await bar.getByRole("link", { name: "Open Communicate" }).click();
  assert.equal(await edit().inputValue(), "Please bring water.");
  await button("Discard temporary replay").waitFor();
  assert.equal(await button("Speak confirmed text").count(), 0);
});

test("Workshop navigation allows cancelling a live microphone on mobile", async () => {
  await page.setViewportSize({ width: 390, height: 844 });
  try {
    await page.goto(route);
    await button("Start live recording").click();
    await button("Finish and review").waitFor();
    const nav = page.getByRole("navigation", { name: "Main", exact: true });
    await nav.getByRole("link", { name: "History" }).click();
    const bar = page.getByRole("complementary", { name: "Communicate activity" });
    await bar.getByText("Recording", { exact: true }).waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await bar.getByRole("button", { name: "Cancel recording" }).click();
    await bar.waitFor({ state: "detached" });
    await nav.getByRole("link", { name: "Communicate", exact: true }).click();
    await button("Start live recording").waitFor();
    await page.getByText(/Live recording cancelled/).waitFor();
  } finally {
    await page.setViewportSize({ width: 1366, height: 900 });
  }
});

// Run separately with a synthetic WAV saying "Start the recording", a
// three-second pause and "Cancel recording". No browser recognizer is mocked.
if (process.env.SV_COMMAND_AUDIO) test("Local command audio starts and cancels the recorder", async () => {
  await page.goto(route);
  await page.locator(".record-main:enabled").waitFor();
  const results = [];
  page.on("response", async res => {
    if (res.url().endsWith("/speech/command") && res.ok()) {
      results.push(await res.json());
    }
  });
  await button("Voice commands").click();
  await button("Listen with local Whisper").click();
  await page.getByText("Listening with local Whisper").waitFor();
  await button("Stop recording").waitFor({timeout:60000});
  await page.getByText(/Recording cancelled/).waitFor({timeout:60000});
  await button("Turn off voice commands").click();
  assert.equal(results[0].command, "start");
  assert.ok(results.some(result => result.command === "cancel"));
  const detail = await (await page.request.get(api + "/sessions/" + route.split("/").pop(), { headers })).json();
  assert.deepEqual(detail.stored_audio, []);
  assert.deepEqual(detail.items, []);
});

// Inject only the command recognition events. The microphone, MediaRecorder,
// local ASR and review flow still run against the disposable local service.
async function commandPage() {
  await page.goto(route);
  await page.locator(".record-main:enabled").waitFor();
  await page.evaluate(() => {
    window.SpeechRecognition = class {
      static async available() { return "available"; }
      processLocally = false;
      start() { window.commandEngine = this; this.onstart(); }
      abort() { this.stopped = true; }
    };
    window.say = (transcript, isFinal = true) => {
      const engine = window.commandEngine;
      const result = Object.assign([{transcript}], {isFinal});
      engine.onresult({resultIndex: 0, results: [result]});
    };
  });
  await button("Voice commands").click();
  assert.equal(await page.evaluate(() => !!window.commandEngine), false);
}

test("Voice commands start, stop for review, protect a draft and cancel a new recording", async () => {
  await commandPage();
  await button("Listen on this device").click();
  await page.getByText("Listening on device", {exact:true}).waitFor();
  assert.ok(await page.evaluate(() => window.commandEngine.processLocally));
  await page.evaluate(() => window.say("Start the recording."));
  await button("Stop recording").waitFor();
  await delay(3200);
  await page.evaluate(() => window.say("Stop recording."));
  await edit().waitFor({timeout:95000});
  assert.match(await edit().inputValue(), /water/i);
  assert.equal(await button("Speak confirmed text").count(), 0);
  await page.evaluate(() => window.say("Start recording"));
  await page.getByText(/to replace your draft/).waitFor();
  assert.match(await edit().inputValue(), /water/i);
  await page.evaluate(() => {
    const engine = window.commandEngine;
    engine.onresult({resultIndex:1, results:[null, {isFinal:true, 0:{transcript:"Start the new recording"}}]});
  });
  await button("Stop recording").waitFor();
  await page.evaluate(() => window.say("Cancel recording"));
  await button("Start recording").waitFor();
  await page.getByText(/Recording cancelled/).waitFor();
  await button("Turn off voice commands").click();
  assert.ok(await page.evaluate(() => window.commandEngine.stopped));
  await page.evaluate(() => window.say("Start recording"));
  assert.ok(await button("Start recording").isVisible());
});

test("Voice commands require opt-in, ignore interim results and stop on permission denial", async () => {
  await commandPage();
  await button("Allow browser speech service and listen").click();
  await page.getByText("Listening with browser service", {exact:true}).waitFor();
  assert.equal(await page.evaluate(() => window.commandEngine.processLocally), false);
  await page.evaluate(() => window.say("Start recording", false));
  await page.evaluate(() => window.say("Don't start recording"));
  assert.ok(await button("Start recording").isVisible());
  await page.evaluate(() => window.commandEngine.onerror({error:"not-allowed"}));
  await page.getByText(/Microphone or speech access denied/).waitFor();
  assert.ok(await page.evaluate(() => window.commandEngine.stopped));
  assert.ok(await button("Start recording").isEnabled());
});

test("Voice commands cancel live capture from another workspace page and then turn off", async () => {
  await commandPage();
  await button("Listen on this device").click();
  await button("Start live recording").click();
  await button("Finish and review").waitFor();
  const nav = page.getByRole("navigation", {name:"Main", exact:true});
  await nav.getByRole("link", {name:"History"}).click();
  const bar = page.getByRole("complementary", {name:"Communicate activity"});
  await bar.getByText("Listening on device").waitFor();
  await page.evaluate(() => window.say("Cancel the recording."));
  await bar.waitFor({state:"detached"});
  assert.ok(await page.evaluate(() => window.commandEngine.stopped));
  await nav.getByRole("link", {name:"Communicate", exact:true}).click();
  await page.getByText(/Live recording cancelled/).waitFor();
  assert.ok(await button("Voice commands").isVisible());
});

test("Recording control stays circular while the microphone opens", async () => {
  await page.goto(route);
  await page.evaluate(() => {
    const media = navigator.mediaDevices;
    const start = media.getUserMedia.bind(media);
    media.getUserMedia = constraints => new Promise(resolve => {
      window.openTestMic = () => resolve(start(constraints));
    });
  });
  const circle = page.locator(".record-main");
  const start = await circle.elementHandle();
  const checkShape = async () => {
    const { width, height } = await start.boundingBox();
    assert.ok(Math.abs(width - height) < 1);
    assert.equal(await start.evaluate(el => getComputedStyle(el).borderRadius), "50%");
  };
  await button("Start recording").click();
  await button("Cancel recording").waitFor();
  await checkShape();
  await page.evaluate(() => window.openTestMic());
  await button("Stop recording").waitFor();
  await checkShape();
  await button("Cancel recording").click();
});

async function checkReplayDuration() {
  const figure = page.getByRole("figure", {name:"Replay your original recording"});
  const player = figure.locator("audio[controls]");
  await player.waitFor();
  const duration = await player.evaluate(el => el.duration);
  assert.ok(Number.isFinite(duration) && duration >= 3);
  assert.match(await figure.locator("figcaption").innerText(), /0:00 \/ 0:0[3-9]/);
  await player.evaluate(el => el.play());
  assert.equal(await player.evaluate(el => el.duration), duration);
  await player.evaluate(el => el.pause());
}

test("Temporary batch replay can be discarded without storing audio", async () => {
  await page.goto(route);
  await button("Start recording").click();
  await button("Stop recording").waitFor();
  await delay(3200);
  await button("Stop recording").click();
  const discard = button("Discard temporary replay");
  await discard.waitFor({ timeout: 95000 });
  const audio = page.getByRole("figure", {name:"Replay your original recording"}).locator("audio");
  assert.match(await audio.getAttribute("src"), /^blob:/);
  await checkReplayDuration();
  await discard.click();
  assert.equal(await audio.count(), 0);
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
  assert.equal(await button("Speak confirmed text").count(), 0);
  const detail = await (await page.request.get(api + "/sessions/" + route.split("/").pop(), { headers })).json();
  assert.deepEqual(detail.stored_audio, []);
  assert.equal(detail.items.at(-1).provider, "local-whisper");
  assert.notEqual(detail.items.at(-1).evidence.processing.reason, "disabled");
});
