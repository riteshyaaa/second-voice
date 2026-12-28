/* Authenticated local browser check; synthetic typing and speech spy only. */
const assert = require('node:assert/strict');
const { randomUUID } = require('node:crypto');
const { chromium } = require(process.env.PLAYWRIGHT_CORE_PATH || 'playwright-core');

async function main() {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, headless: true });
  try {
    const context = await browser.newContext();
    await context.addInitScript(() => {
      window.__spoken = [];
      Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: {
        getVoices: () => [{ localService: true, name: 'Synthetic Hindi voice', lang: 'hi-IN' }, { localService: true, name: 'Synthetic English voice', lang: 'en-IN' }],
        speak: (utterance) => { window.__spoken.push(utterance.text); window.__last = utterance; utterance.onstart(); },
        cancel: () => { window.__cancelled = true; },
        pause: () => window.__last.onpause(), resume: () => window.__last.onresume(),
      } });
      window.SpeechSynthesisUtterance = class { constructor(text) { this.text = text; } };
    });
    const page = await context.newPage();
    const backend = process.env.PHASE8_BACKEND_URL || 'http://localhost:18000';
    const frontend = process.env.PHASE8_FRONTEND_URL || 'http://localhost:13000';
    const auth = await page.request.post(`${backend}/api/v1/auth/register`, { data: {
      email: `phase8-${randomUUID()}@example.com`, password: 'BrowserCheck123!',
    } });
    assert.equal(auth.status(), 200);
    const token = (await auth.json()).access_token;
    await page.context().addCookies([{ name: "sv_dev", value: token, url: "http://localhost:18000", httpOnly: true, sameSite: "Strict" }]);
    const marker = require("node:crypto").createHash("sha256").update(token).digest("hex");
    const session = await page.request.post(`${backend}/api/v1/audio/sessions`, {
      headers: { Authorization: `Bearer ${token}` }, data: { title: 'Phase 8 browser' },
    });
    assert.equal(session.status(), 200);
    const sid = (await session.json()).id;
    await page.goto(frontend);
    await page.evaluate((value) => localStorage.setItem('sv_session', value), marker);
    await page.goto(`${frontend}/communicate/${sid}`);
    await page.getByRole("button", {name:"Language and recording settings", exact:true}).click();
    const group = page.getByRole('group', { name: 'Language you will speak' });
    await group.getByRole('button', { name: 'Detect automatically' }).click();
    assert.equal(await group.getByRole('button', { name: 'Detect automatically' }).getAttribute('aria-pressed'), 'true');
    await group.getByRole('button', { name: 'Hinglish' }).click();
    await page.getByText('Writing and speech preferences').click();
    await page.getByLabel('Language for confirmed speech').selectOption('hi');
    await page.getByLabel('Preferred writing script').selectOption('roman');
    await page.getByText("Type your sentence", {exact:true}).click();
    await page.getByLabel('Type your sentence').fill('I need help.');
    await page.getByRole('button', { name: 'Understand', exact: true }).click();
    await page.getByLabel('Edit suggestion').waitFor();
    assert.equal(await page.getByLabel('Edit suggestion').inputValue(), 'I need help.');
    await page.getByRole('button', { name: /Translate editor to/ }).click();
    await page.getByText(/Translated suggestion from phrasebook/).waitFor();
    const translated = await page.getByLabel('Edit suggestion').inputValue();
    assert.match(translated, /मुझे/);
    await page.getByRole('button', {name: /Show Roman spelling/}).click();
    await page.getByText(/Spelling preview: mujhe madad chahiye/i).waitFor();
    assert.equal(await page.getByLabel('Edit suggestion').inputValue(), translated);
    assert.equal(await page.getByRole('button', {name: /locked until confirmed/}).isDisabled(), true);
    await page.getByRole('button', { name: /Confirm my edit/ }).click();
    await page.getByText(/Confirmed — only this text can be spoken/).waitFor();
    await page.getByRole('button', { name: 'Speak confirmed text', exact: true }).click();
    await page.waitForFunction(() => window.__spoken.length > 0);
    assert.deepEqual(await page.evaluate(() => window.__spoken), [translated]);
    const button = name => page.getByRole('button', {name, exact:true});
    await button("Pause speech").click();
    await button("Resume speech").click();
    await button("Stop").click();
    assert.ok(await page.evaluate(() => window.__cancelled));
    await button("Repeat confirmed message").click();
    await page.waitForFunction(() => window.__spoken.length === 2);
    assert.deepEqual(await page.evaluate(() => window.__spoken), [translated, translated]);
    await button("Stop").click();
    await button("Preview fixed sample").click();
    await page.waitForFunction(() => window.__spoken.length === 3);
    assert.notEqual(await page.evaluate(() => window.__spoken[2]), translated);
    await button("Stop").click();
    await page.goto(frontend + "/board");
    await page.getByRole("button", {name:/Review: I need water/}).first().click();
    assert.deepEqual(await page.evaluate(() => window.__spoken), []);
    await button("Confirm and speak card").click();
    await page.waitForFunction(() => window.__spoken[0] === "I need water.");
    await button("Stop speech").click();
    await button("Add I need water. to favorites").click();
    await button("Remove I need water. from favorites").waitFor();
    await page.goto(frontend + "/communicate/" + sid);
    await button("Review I need water.").press("Enter");
    await button("Cancel favorite").click();
    assert.deepEqual(await page.evaluate(() => window.__spoken), []);
    await button("Review I need water.").press("Space");
    await button("Confirm and speak favorite").click();
    await page.waitForFunction(() => window.__spoken[0] === "I need water.");
    await button("Stop phrase").click();
    console.log("PASS spelling, lock, pause/resume, stop, repeat, preview and board");
    const approved = await page.request.get(`${backend}/api/v1/sessions/${sid}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    assert.equal(approved.status(), 200);
    console.log(JSON.stringify({ authenticated: true, autoAndMixedSelection: true,
      speechLanguage: 'hi', scriptPreference: 'roman', translatedEditor: true,
      exactConfirmationVisible: true, confirmedSpeechExact: true, approvedSessionReadable: true }));
  } finally {
    await browser.close();
  }
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
