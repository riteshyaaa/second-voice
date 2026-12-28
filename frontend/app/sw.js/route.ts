import { createHash } from "node:crypto";
import { shell } from "@/lib/offline";

export function GET() {
  const version = createHash("sha256").update(shell).digest("hex");
  const worker = `
const html = ${JSON.stringify(shell)};
const prefix = "second-voice-write-";
const name = prefix + "${version}";
function documentResponse() {
  return new Response(html, {headers: {
    "Content-Type":"text/html; charset=utf-8", "Cache-Control":"no-store", "X-Frame-Options":"DENY"
  }});
}
self.addEventListener("install", event => {
  event.waitUntil(caches.open(name).then(cache => cache.put("/write", documentResponse())));
});
// No forced activation, claiming, reload or background sync.
self.addEventListener("activate", event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys
    .filter(key => key.startsWith(prefix) && key !== name)
    .map(key => caches.delete(key)))));
});
async function repair() {
  try {
    const cache = await caches.open(name);
    const cached = await cache.match("/write");
    if (!cached || await cached.text() !== html) await cache.put("/write", documentResponse());
  } catch { /* The installed worker still has the approved document. */ }
}
async function navigate(request) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 6500);
  try {
    const response = await fetch(request, {cache:"no-store", signal:controller.signal});
    if (response.status < 500) return response;
  } catch { /* Navigation failure. Never retry user operations. */ }
  finally { clearTimeout(timer); }
  // The root is the main website. A failed load must not present writing
  // under the homepage URL or make an installed app appear to start there.
  if (new URL(request.url).pathname === "/") {
    return new Response("<!doctype html><html lang='en'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Second Voice offline</title><main><h1>Second Voice is offline</h1><p>Reconnect to open the main website.</p><p><a href='/write'>Open offline writing</a></p></main></html>", {
      status: 503, headers: {"Content-Type":"text/html; charset=utf-8", "Cache-Control":"no-store"}
    });
  }
  return documentResponse();
}
self.addEventListener("fetch", event => {
  const r = event.request, url = new URL(r.url);
  if (r.method !== "GET" || r.mode !== "navigate" || r.destination !== "document" ||
      url.origin !== location.origin || r.headers.has("Authorization") ||
      r.headers.has("RSC") || r.headers.has("Next-Router-Prefetch")) return;
  if (url.pathname === "/write") {
    // Don't block writing on mutable storage or trust cached headers.
    event.respondWith(documentResponse());
    event.waitUntil(repair());
  }
  else if (["/", "/communicate", "/board", "/login", "/register", "/settings", "/history",
            "/vocabulary", "/learn", "/calibration", "/onboarding"].includes(url.pathname)
           || /^\\/communicate\\/[^/]+$/.test(url.pathname)) {
    event.respondWith(navigate(r));
  }
});
`;
  return new Response(worker, {headers: {"Content-Type":"text/javascript", "Cache-Control":"no-store"}});
}
