/* Offline test build only. Never run against the working source tree. */
const fs = require("node:fs");
const path = require("node:path");
const { createRequire } = require("node:module");
const root = fs.realpathSync(".");
const source = fs.realpathSync(path.join(__dirname, ".."));
if (root === source || !fs.existsSync(".sv17-disposable")) throw Error("Use an isolated frontend copy");
const load = createRequire(path.join(root,"package.json"));
const { createInstrumenter } = load("istanbul-lib-instrument");

const baseline = {};
for (const dir of ["app","lib","components"]) {
  for (const file of fs.readdirSync(path.join(source,dir), {recursive:true})) {
    const key = dir+"/"+file.replaceAll("\\","/");
    if (!/\.tsx?$/.test(key) || key === "lib/offline.ts" ||
        (dir === "app" && !key.endsWith("/page.tsx"))) continue;
    const input = fs.readFileSync(path.join(source,key),"utf8");
    if (dir === "app" && !input.includes("use client")) continue;
    const instrument = createInstrumenter({
      esModules:true, compact:false, coverageGlobalScope:"globalThis",
      coverageGlobalScopeFunc:false, parserPlugins:["typescript", ...(key.endsWith("tsx") ? ["jsx"] : [])]
    });
    const result = instrument.instrumentSync(input,key);
    const {s,b,hash} = instrument.lastFileCoverage();
    baseline[key] = {s,b,hash};
    fs.writeFileSync(key,"// @ts-nocheck\n"+result);
  }
}
fs.writeFileSync("sv17-zero.json", JSON.stringify(baseline));
