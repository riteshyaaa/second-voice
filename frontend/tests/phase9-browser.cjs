/* Local disposable backend, installed Chrome voices. No speech spy or audio capture. */
const assert = require("node:assert/strict");
const {randomUUID} = require("node:crypto");
const {chromium} = require(process.env.PLAYWRIGHT_CORE_PATH || "playwright-core");

async function main() {
  const api = "http://localhost:18000/api/v1";
  const front = "http://localhost:13000";
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH,
    headless: true, args: ["--mute-audio"]});
  const page = await browser.newPage();
  page.setDefaultTimeout(12000);
  let headers;
  try {
    const register = await page.request.post(api+"/auth/register", {data:{
      email: randomUUID()+"@example.com", password: randomUUID()}});
    const token = (await register.json()).access_token;
    await page.context().addCookies([{ name: "sv_dev", value: token, url: "http://localhost:18000", httpOnly: true, sameSite: "Strict" }]);
    const marker = require("node:crypto").createHash("sha256").update(token).digest("hex");
    assert.ok(token);
    headers = {Authorization: "Bearer "+token};
    const session = await page.request.post(api+"/audio/sessions", {headers, data:{title:"Speech test"}});
    const sid = (await session.json()).id;
    await page.goto(front);
    await page.evaluate(t => localStorage.setItem("sv_session", t), marker);
    await page.goto(front+"/communicate/"+sid);
    const button = name => page.getByRole("button", {name, exact:true});
    const voice = page.getByRole("combobox", {name:/^Voice/});
    await page.waitForFunction(() => speechSynthesis.getVoices().some(v=>v.localService && v.lang.startsWith("en-")));
    await voice.selectOption({index:1});
    const selected = await voice.inputValue();
    await page.getByLabel("Volume", {exact:true}).press("Home");
    const saved = page.waitForResponse(r=>r.url().endsWith("/preferences") && r.request().method()==="PATCH");
    await button("Save speech preferences").click();
    assert.equal((await saved).status(),200);
    await page.reload();
    await page.waitForFunction(name => Array.from(document.querySelectorAll("select")).some(s=>s.value===name), selected);
    assert.equal(await page.getByLabel("Volume", {exact:true}).inputValue(),"0");
    await page.getByText("Type your sentence", {exact:true}).click();
    await page.getByLabel("Type your sentence").fill("I need help.");
    await button("Understand").click();
    await page.getByLabel("Edit suggestion").fill("Riya, please do not take 15 milligrams of aspirin at noon.");
    await button("Confirm my edit").click();
    await button("Speak confirmed text").waitFor();
    await page.evaluate(() => {
      window.events = [];
      new MutationObserver(() => {
        const status = document.body.innerText.match(/Speech — (Preparing|Ready|Playing|Completed|Cancelled|Failed)/)?.[1];
        if (status && window.events.at(-1)?.[0] !== status) window.events.push([status,performance.now()]);
      }).observe(document.body,{subtree:true,childList:true,characterData:true});
      document.addEventListener("click",e=>{
        if(e.target.textContent==="Speak confirmed text") window.start=performance.now();
      },true);
    });
    await button("Speak confirmed text").click();
    await page.getByText("Speech — Completed", {exact:true}).waitFor();
    console.log(selected, await page.evaluate(()=>window.events.map(([s,t])=>[s,Math.round(t-window.start)])));
    await button("Repeat confirmed message").click();
    await button("Pause speech").waitFor();
    await button("Stop").click();
    await page.getByText("Speech — Cancelled", {exact:true}).waitFor();
    await page.waitForFunction(()=>!speechSynthesis.pending && !speechSynthesis.speaking);
    console.log("PASS muted API events and stop, no listening assessment");
  } finally {
    if (headers) await page.request.delete(api+"/account/data", {headers});
    await browser.close();
  }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
