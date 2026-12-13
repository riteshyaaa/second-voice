// Playwright shim used only with the disposable instrumented build.
const fs = require("node:fs");
const path = require("node:path");
const {chromium} = require(process.env.SV_REAL_PLAYWRIGHT);
const root = process.env.SV_FRONT;
const totals = JSON.parse(fs.readFileSync(path.join(root,"sv17-zero.json")));
const dest = path.join(root,"hits-"+process.pid+".json");
const merge = (snapshot) => {
  for (const [name,{s,b}] of Object.entries(snapshot)) {
    if (!Object.hasOwn(totals,name)) continue;
    const target = totals[name];
    for (const id of Object.keys(target.s)) if (s[id] > 0) target.s[id] = 1;
    for (const [id,arms] of Object.entries(target.b))
      arms.forEach((_,i) => { if (b[id]?.[i] > 0) arms[i] = 1; });
  }
};
exports.chromium = {async launch(options) {
  const browser = await chromium.launch(options);
  async function collect() {
    for (const context of browser.contexts()) for (const page of context.pages()) {
      if (!page.url().startsWith("http://localhost:13000/")) continue;
      const counters = await page.evaluate(() => Object.fromEntries(
        Object.entries(globalThis.__coverage__ || {}).map(([k,{s,b}]) => [k,{s,b}])
      )).catch(() => null); // A navigation can destroy the execution context.
      if (counters) merge(counters);
    }
  }
  let pending = null;
  const timer = setInterval(() => {
    if (!pending) pending = collect().finally(() => { pending = null; });
  }, 500);
  timer.unref();
  const close = browser.close.bind(browser);
  browser.close = async (...args) => {
    clearInterval(timer);
    try {
      await pending;
      await collect();
      fs.writeFileSync(dest, JSON.stringify(totals));
    } finally { await close(...args); }
  };
  return browser;
}};
