import { createHash } from "node:crypto";
import { API_URL } from "./api";
// Static editorial copy only. Never interpolate account cards or request data.
export const publicGroups = [
  ["Quick answers · तुरंत जवाब", [
    ["Yes", "हाँ"], ["No", "नहीं"], ["Stop", "रुकिए"], ["Help", "मदद कीजिए"],
  ]],
  ["Food and drink · खाना और पानी", [
    ["I need water.", "मुझे पानी चाहिए"], ["I am hungry.", "मुझे भूख लगी है।"],
    ["No more, thank you.", "बस, धन्यवाद।"],
  ]],
  ["Comfort · आराम", [
    ["I need the toilet.", "मुझे शौचालय जाना है।"], ["I am tired.", "मुझे थकान हो रही है।"],
    ["I am in pain.", "मुझे दर्द हो रहा है।"], ["Help me sit up.", "बैठने में मदद कीजिए।"],
  ]],
  ["Requests · अनुरोध", [
    ["Please wait.", "कृपया प्रतीक्षा करें"], ["Please repeat that.", "फिर से कहिए।"],
    ["Please give me space.", "कृपया मुझे थोड़ी जगह दीजिए।"],
  ]],
  ["Social · बातचीत", [
    ["Hello", "नमस्ते"], ["Thank you", "धन्यवाद"], ["How are you?", "आप कैसे हैं?"],
  ]],
  ["Activities · गतिविधियाँ", [
    ["Let's go outside.", "बाहर चलें।"], ["I want to rest.", "मुझे आराम करना है।"],
    ["Please call my family.", "मेरे परिवार को फ़ोन कीजिए।"],
  ]],
] as const;

const health = new URL(API_URL.replace(/\/$/, "") + "/healthz", "https://relative.invalid");
const endpoint = health.origin === "https://relative.invalid" ? health.pathname : health.href;
const documentTemplate = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; worker-src 'self'; script-src 'sha256-SCRIPT_HASH'; style-src 'unsafe-inline'; manifest-src 'self'; img-src 'self'; connect-src 'self' ${health.origin}; base-uri 'none'; form-action 'none'">
<link rel="icon" href="/voice-192.png">
<link rel="manifest" href="/manifest.webmanifest"><title>Write · Second Voice</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:46rem;padding:1rem;background:#08151c;color:#eafafa;font:1.1rem/1.55 system-ui;overflow-wrap:anywhere}
a,summary{color:#99efe3;display:inline-block;padding:.65rem 0;min-height:48px;cursor:pointer}
button,textarea{font:inherit;color:inherit;background:#15212a;border:2px solid #99efe3;border-radius:.7rem;padding:.65rem;min-height:48px;max-width:100%;overflow-wrap:anywhere}
button{cursor:pointer}button:disabled{border-style:dashed;color:#c1ced1;cursor:default}
.primary:enabled,[aria-pressed=true]{background:#99efe3;color:#003732;font-weight:bold}
textarea{display:block;width:100%;margin:.5rem 0;font-size:1.3rem}
.row{display:flex;gap:.6rem;flex-wrap:wrap}h1,h2,p{margin:.6rem 0}h1{font-size:1.6rem}h2{font-size:1.2rem}
:focus-visible{outline:4px solid #ffce69;outline-offset:3px}
#message{white-space:pre-wrap;font-size:2rem;line-height:1.55}
.contrast body,.contrast button,.contrast textarea{background:black;color:white;border-color:white}
.contrast a,.contrast summary{color:yellow}.large button,.large summary,.large a{min-height:64px}
.roomy .row{gap:1rem}details{margin-top:1rem;border-top:1px solid #91bcb8}
</style></head><body><a href="#draft">Skip to writing</a>
<main><h1>Second Voice · Write</h1>
<p role="status" id="status">Writing available. Checking connection…</p>
<p>Your words stay on this screen. No saving, sending or speech. Clear before sharing this device.</p>
<section id="editor"><label for="draft">Your message</label>
<textarea rows="3" maxlength="4000" id="draft" autocomplete="off" autocorrect="off" spellcheck="false" dir="auto"></textarea>
<div class="row"><button id="show" class="primary" disabled>Show message</button><button id="clear">Clear / Cancel</button></div>
<h2>Quick phrases</h2><p>Choose on an empty page, then review. Help displays words only. It does not call anyone.</p>
<div class="row" role="group" aria-label="Phrase language">
<button id="en" aria-pressed="true">English</button><button id="hi" lang="hi" aria-pressed="false">हिन्दी</button></div>
<div id="board">${publicGroups.map(([title, pairs], i) => {
  const [en, hi] = title.split(" · ");
  const heading = en + ' · <span lang="hi">' + hi + '</span>';
  const buttons = '<div class="row">' + pairs.map(([english, hindi]) =>
    '<button lang="en">' + english + '</button><button lang="hi" hidden>' + hindi + '</button>').join("") + '</div>';
  return i ? '<details><summary>' + heading + '</summary>' + buttons + '</details>'
    : '<h2>' + heading + '</h2>' + buttons;
}).join("")}</div></section>
<section hidden id="display"><p id="message" tabindex="-1" dir="auto"></p><button id="edit">Edit message</button> <button id="dismiss">Stop showing and clear</button></section>
<details><summary>Display settings</summary><div class="row">
<button id="zoom" aria-pressed="false">Double text</button>
<button id="contrast" aria-pressed="false">High contrast</button>
<button id="large" aria-pressed="false">Large controls</button></div>
<p id="storage">Display choices are shared on this browser.</p></details>
<details><summary>Connection and installation</summary>
<p id="inference"></p><p id="voices"></p>
<p>Account unchecked. Recognition, AI and confirmed speech require the full app and server. Cloud access is unverified.</p>
<button id="retry">Check connection</button>
<p id="ready">Offline setup unverified. First use requires a connection.</p>
<p>Once ready, use your browser menu to install or add to Home Screen. On iPhone try Share, then Add to Home Screen. If unavailable, bookmark /write. Clearing site data may require online setup again.</p>
<button id="update">Check for update</button><p id="version" role="status"></p></details>
<a id="home" href="/">Open full app (leaves writing)</a></main>
<script>
"use strict";
const el = id => document.getElementById(id);
const draft = el("draft");
const phrases = el("board").querySelectorAll("button");
for(const lang of ["en","hi"]) el(lang).onclick = () => {
  for(const id of ["en","hi"]) el(id).setAttribute("aria-pressed",String(id===lang));
  for(const button of phrases) button.hidden = button.lang!==lang;
};
function sync(){
  el("show").disabled = !draft.value.trim();
  for(const button of phrases) button.disabled = !!draft.value;
}
draft.oninput = sync;
for(const button of phrases) button.onclick = () => {
  if (!draft.value) draft.value = button.textContent;
  sync(); draft.focus();
};
function present(on){
  el("editor").hidden = on;
  el("display").hidden = !on;
  el("message").textContent = on ? draft.value : "";
  (on ? el("message") : draft).focus();
}
el("show").onclick = () => present(true);
el("edit").onclick = () => present(false);
function clearText(){ draft.value = ""; sync(); present(false); }
el("clear").onclick = el("dismiss").onclick = clearText;
el("home").onclick = e => { if(draft.value && !confirm("Leave and lose your message?")) e.preventDefault(); };
addEventListener("pagehide", clearText);
addEventListener("pageshow", e => { if(e.persisted) clearText(); });
addEventListener("storage", e => { if(!e.key || e.key==="sv_session") clearText(); });
const root = document.documentElement;
function read(key){
  try{return localStorage.getItem("sv_display_"+key)}catch{return null}
}
root.classList.toggle("roomy",read("spacing")==="roomy");
for(const id of ["zoom","contrast","large"]){
  function apply(value){
    el(id).setAttribute("aria-pressed",String(value));
    el(id).textContent = el(id).textContent.replace(/^✓ /,"");
    if(value) el(id).textContent = "✓ "+el(id).textContent;
    root.classList.toggle(id,value);
    if(id==="zoom") root.style.fontSize = value ? "200%" : "";
  }
  apply(read(id)==="true" || (id==="large" && read("simple")==="true"));
  el(id).onclick = () => {
    const next = !root.classList.contains(id);
    apply(next);
    try{localStorage.setItem("sv_display_"+id,String(next))}
    catch{el("storage").textContent="Display changes apply to this page only."}
  };
}
function voices(){
  const local = window.speechSynthesis?.getVoices().filter(v=>v.localService===true) || [];
  el("voices").textContent = "Reported local voices (untested): English " +
    local.filter(v=>/^en(-|$)/i.test(v.lang)).length + ", Hindi " +
    local.filter(v=>/^hi(-|$)/i.test(v.lang)).length + ".";
}
voices(); window.speechSynthesis?.addEventListener("voiceschanged",voices);
let pending;
async function check(){
  pending?.abort();
  const controller = pending = new AbortController();
  const timer = setTimeout(()=>controller.abort(),3500);
  let result = "Server unreachable. Write here or check again.";
  let model = "Local recognition unknown.";
  try{
    const response = await fetch(${JSON.stringify(endpoint)}, {signal:controller.signal,cache:"no-store",credentials:"omit",redirect:"error"});
    result = "Server unavailable or incompatible. Write here.";
    if(response.ok){
      const data = await response.json();
      if(data.ok===true && typeof data.asr_provider==="string"){
        result = "Server reachable. Writing stays here.";
        if(data.asr_provider==="local-whisper")
          model = data.asr_model_ready===true && data.asr_circuit_open===false ?
            "Server reports local Whisper ready. Inference untested." : "Local Whisper unavailable.";
        else model = "Local Whisper is not the primary provider.";
      }
    }
  }catch{}finally{clearTimeout(timer)}
  if(controller!==pending) return;
  const status = (navigator.onLine ? "Browser online. " : "Browser offline. ") + result;
  if(el("status").textContent!==status) el("status").textContent=status;
  el("inference").textContent=model;
}
el("retry").onclick=check;
for(const event of ["online","offline","pageshow"]) addEventListener(event,check);
addEventListener("pagehide",()=>{pending?.abort();pending=null});
el("update").disabled=true;
if("serviceWorker" in navigator){
  navigator.serviceWorker.register("/sw.js",{updateViaCache:"none"}).then(reg=>{
    const note = text=>el("version").textContent=text;
    function watch(){
      const worker=reg.installing;
      if(worker) worker.onstatechange=()=>{
        if(worker.state==="redundant") note("Setup failed. Reconnect and check again.");
        if(worker.state==="installed" && reg.active) waiting();
      };
    }
    function waiting(){note("Update waiting. Finish communication, close all Second Voice tabs and reopen.");}
    reg.onupdatefound=watch;watch();
    if(reg.waiting) waiting();
    el("update").disabled=false;
    el("update").onclick=async()=>{
      try{await reg.update(); if(reg.waiting) waiting(); else note(reg.installing?"Checking update…":"No pending update.");}
      catch{note("Cannot check now. Reconnect and try again.");}
    };
    navigator.serviceWorker.ready.then(()=>el("ready").textContent="Offline writing initialized. Bookmark /write.");
  }).catch(()=>el("ready").textContent="Offline setup failed. Retry online in a secure browser.");
}
</script></body></html>`;

const script = documentTemplate.split("<script>")[1].split("</script>")[0];
export const shell = documentTemplate.replace("SCRIPT_HASH",
  createHash("sha256").update(script).digest("base64"));
