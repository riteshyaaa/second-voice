/* Phase 0 browser smoke. Run with PLAYWRIGHT_CORE_PATH and CHROMIUM_PATH set.
 * Uses a disposable account and Chromium's synthetic microphone, never live audio. */
const assert = require('node:assert/strict');
const { randomUUID } = require('node:crypto');
const { chromium } = require(process.env.PLAYWRIGHT_CORE_PATH || 'playwright-core');

const front = process.env.GATE_A_FRONTEND_URL || 'http://localhost:13000';
const back = process.env.GATE_A_BACKEND_URL || 'http://localhost:18000';
const email = `gatea-${randomUUID()}@example.com`;
const password = `GateA-${randomUUID()}!`;
const results = [];
let browser;
async function check(name, fn) { await fn(); results.push(name); console.log(`PASS ${name}`); }
async function api(page, path, options = {}) {
  const token = await page.evaluate(() => localStorage.getItem('sv_session'));
  return page.request.fetch(`${back}${path}`, {
    ...options, headers: { Origin: front, "X-SV-Session": token, ...(options.headers || {}) },
  });
}
async function main() {
  browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, headless: true,
    args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'] });
  const context = await browser.newContext({ permissions: ['microphone'], baseURL: front });
  await context.addInitScript(() => {
    window.__speechCalls = [];
    window.__speechCancels = 0;
    Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: {
      getVoices: () => [{ localService: true, name: 'Gate A simulated voice', lang: 'en-IN' }],
      speak: (u) => window.__speechCalls.push(u.text),
      cancel: () => { window.__speechCancels += 1; },
    }});
    window.SpeechSynthesisUtterance = class { constructor(text) { this.text = text; } };
  });
  const page = await context.newPage();
  const responses = [];
  page.on('response', r => {
    if (new URL(r.url()).port === new URL(back).port && /transcription|\/audio/.test(r.url()))
      responses.push({ url: r.url(), status: r.status() });
  });
  await check('registration', async () => {
    await page.goto('/register');
    await page.getByRole('textbox', { name: 'Name' }).fill('Gate A test');
    await page.getByRole('textbox', { name: 'Email' }).fill(email);
    await page.getByLabel('Password').fill(password);
    await page.getByRole('button', { name: 'Create account' }).click();
    await page.waitForURL(/\/onboarding/, { timeout: 30000 });
    assert.ok(await page.evaluate(() => localStorage.getItem('sv_session')));
  });
  await check('authenticated workspace', async () => {
    await page.goto('/communicate');
    await page.waitForURL(/\/communicate\/\d+/, { timeout: 30000 });
    await page.getByRole('heading', { name: 'Say it your way' }).waitFor();
  });
  const sessionId = Number(page.url().match(/communicate\/(\d+)/)[1]);
  await check('cancel reconstruction keeps original and ignores late result', async () => {
    const delayed = async route => {
      await new Promise(resolve => setTimeout(resolve, 1200));
      try { await route.continue(); } catch { /* cancelled browser request */ }
    };
    await page.route('**/api/v1/reconstruction', delayed);
    await page.getByText("Type your sentence", {exact:true}).click();
    await page.getByRole('textbox', { name: 'Type your sentence' }).fill('I need water');
    await page.getByRole('button', { name: 'Understand' }).click();
    await page.getByRole('region', { name: /Understanding/ }).getByRole('button', { name: 'Stop waiting' }).click();
    await page.getByText(/Stopped waiting for reconstruction/).waitFor();
    await page.waitForTimeout(1500);
    assert.equal(await page.getByRole('button', { name: 'Speak (locked until confirmed)' }).isDisabled(), true);
    await page.unroute('**/api/v1/reconstruction', delayed);
  });
  await check('recording cancel leaves no upload', async () => {
    const before = responses.length;
    await page.getByRole('button', { name: 'Start batch recording' }).click();
    await page.getByRole('button', { name: 'Cancel recording' }).click();
    await page.getByText(/Recording cancelled/).waitFor();
    assert.equal(responses.length, before);
  });
  await check('unconsented simulated recording and labelled ASR failure', async () => {
    await page.getByRole("button", {name:"Language and recording settings", exact:true}).click();
    await page.getByText('Recording options and permissions').click();
    assert.equal(await page.getByLabel(/Keep my next recording/).isChecked(), false);
    await page.getByRole('button', { name: 'Start batch recording' }).click();
    await page.getByRole('button', { name: 'Stop recording' }).waitFor();
    await page.waitForTimeout(850);
    await page.getByRole('button', { name: 'Stop recording' }).click();
    await page.getByText(/Transcription failed.*Your recording was not kept/s).waitFor({ timeout: 30000 });
    assert.ok(responses.some(r => r.url.includes('/transcription/file') && r.status === 409), JSON.stringify(responses));
    const detail = await (await api(page, `/api/v1/sessions/${sessionId}`)).json();
    assert.equal(detail.stored_audio.length, 0);
  });
  await check('typing, reconstruction, original preservation, locked speech', async () => {
    await page.getByRole('textbox', { name: 'Type your sentence' }).fill('Please bring water');
    await page.getByRole('button', { name: 'Understand' }).click();
    await page.getByRole('button', { name: 'Accept suggestion' }).waitFor();
    await page.getByText('Please bring water', { exact: true }).first().waitFor();
    assert.equal(await page.getByRole('button', { name: 'Speak (locked until confirmed)' }).isDisabled(), true);
    assert.equal(await page.evaluate(() => window.__speechCalls.length), 0);
    assert.equal((await api(page, '/api/v1/speech/synthesize', { method: 'POST',
      data: { approved_message_id: 99999999, voice: '', speed: 1 } })).status(), 404);
  });
  await check('reject and edit preserve original; confirmation allows speech', async () => {
    await page.getByRole('button', { name: 'Reject suggestion' }).click();
    await page.getByText(/Rejected\. Your original words are kept/).waitFor();
    assert.equal(await page.getByRole('button', { name: 'Speak (locked until confirmed)' }).isDisabled(), true);
    await page.getByRole('textbox', { name: 'Type your sentence' }).fill('Please bring water');
    await page.getByRole('button', { name: 'Understand' }).click();
    await page.getByRole('textbox', { name: 'Edit suggestion' }).fill('Please bring a glass of water');
    await page.getByRole('button', { name: 'Accept suggestion' }).click();
    await page.getByText(/Use Confirm my edit to approve the exact words shown/).waitFor();
    assert.equal(await page.getByRole('button', { name: 'Speak (locked until confirmed)' }).isDisabled(), true);
    await page.getByRole('button', { name: 'Confirm my edit' }).click();
    await page.getByText(/Confirmed\. Only this text can now be spoken/).waitFor();
    await page.getByRole('button', { name: 'Speak confirmed text' }).click();
    await page.waitForFunction(() => window.__speechCalls.length > 0);
    assert.deepEqual(await page.evaluate(() => window.__speechCalls), ['Please bring a glass of water']);
    await page.getByRole('button', { name: 'Stop', exact: true }).click();
    assert.ok(await page.evaluate(() => window.__speechCancels > 0));
  });
  await check('edit after confirmation relocks speech', async () => {
    await page.getByRole('textbox', { name: 'Edit suggestion' }).fill('Changed after approval');
    assert.equal(await page.getByRole('button', { name: 'Speak (locked until confirmed)' }).isDisabled(), true);
  });
  await check('consented upload and revocation', async () => {
    await page.getByLabel(/Keep my next recording/).check();
    await page.getByRole('button', { name: 'Start batch recording' }).click();
    await page.getByRole('button', { name: 'Stop recording' }).waitFor();
    await page.waitForTimeout(850);
    await page.getByRole('button', { name: 'Stop recording' }).click();
    await page.getByText(/Your recording was kept with consent/).waitFor({ timeout: 30000 });
    assert.ok(responses.some(r => /\/audio(?:\?|$)/.test(r.url) && r.status === 200));
    const detail = await (await api(page, `/api/v1/sessions/${sessionId}`)).json();
    assert.equal(detail.stored_audio.length, 1);
    await page.getByRole('button', { name: /Revoke storage for recording/ }).click();
    await page.getByText(/Recording storage revoked/).waitFor();
    const after = await (await api(page, `/api/v1/sessions/${sessionId}`)).json();
    assert.equal(after.stored_audio.length, 0);
  });
  if (process.env.PHASE5A_BROWSER === '1') {
    await require('./phase5a-browser.cjs').run({ page, check, api });
  }
  await check('communication board fallback and logout', async () => {
    await page.getByRole('link', { name: 'Communication board' }).click();
    await page.waitForURL(/\/board/);
    await page.getByText('More',{exact:true}).click();
    await page.getByRole('button', { name: 'Log out' }).click();
    await page.waitForURL(front + '/');
    await page.getByRole('heading', { name: /Your words.*Your pace/ }).waitFor();
    await page.goto('/communicate');
    await page.waitForURL(/\/login/);
    await page.getByRole('textbox', { name: 'Email' }).waitFor();
    assert.equal((await page.request.get(`${back}/api/v1/auth/me`)).status(), 401);
  });
  await check('login to existing test account', async () => {
    await page.getByRole('textbox', { name: 'Email' }).fill(email);
    await page.getByLabel('Password').fill(password);
    await page.getByRole('button', { name: 'Log in' }).click();
    await page.waitForURL(/\/communicate\/\d+/);
  });
  await check('new tabs and reloads resume the signed-in workspace', async () => {
    const workspace = page.url();
    const second = await context.newPage();
    const initial = await second.request.get('/', { maxRedirects: 0 });
    assert.equal(initial.status(), 307);
    assert.equal(new URL(initial.headers().location, front).pathname, '/communicate');
    const resolved = await second.request.get('/communicate', { maxRedirects: 0 });
    assert.equal(resolved.status(), 307);
    assert.equal(new URL(resolved.headers().location, front).href, workspace);
    await second.goto('/');
    await second.waitForURL(workspace);
    await second.getByRole('heading', { name: 'Say it your way' }).waitFor();
    await second.reload();
    await second.getByRole('heading', { name: 'Say it your way' }).waitFor();
    assert.equal(second.url(), workspace);
    await second.getByRole('navigation', { name: 'Footer' }).getByText('Try the demo').click();
    await second.getByRole('heading', { name: 'Hear a sample.' }).waitFor();
    assert.equal(page.url(), workspace);
    await second.close();
  });
  console.log(`RESULT ${results.length} browser checks passed; synthetic microphone and speech spy only`);
}
main().catch(e => { console.error(`FAIL ${results.length + 1}: ${e.stack || e}`); process.exitCode = 1; })
  .finally(async () => { if (browser) await browser.close(); });
