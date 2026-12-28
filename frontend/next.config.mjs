import { fileURLToPath } from "node:url";

/** @type {import('next').NextConfig} */
const nextConfig = {
  devIndicators: false,
  async redirects() {
    // Route the initial document before rendering. The API still authenticates
    // the workspace request. Hash fragments never reach the server.
    return ["sv_dev", "__Host-sv"].map(key => ({
      source: "/",
      has: [{ type: "cookie", key }],
      missing: [{ type: "query", key: "view", value: "overview" }],
      destination: "/communicate",
      permanent: false,
    }));
  },
  async headers() {
    const origin = new URL(process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").origin;
    const socket = origin.replace(/^http/, "ws");
    const policy = [
      "default-src 'self'", "base-uri 'none'", "object-src 'none'", "frame-ancestors 'none'",
      "form-action 'self'", "img-src 'self' data: blob:", "media-src 'self' blob:",
      "worker-src 'self' blob:", "style-src 'self' 'unsafe-inline'",
      "script-src 'self' 'unsafe-inline'" + (process.env.NODE_ENV === "development" ? " 'unsafe-eval'" : ""),
      `connect-src 'self' ${origin} ${socket}`,
    ].join("; ");
    return [{source: "/:path*", headers: [
      {key: "Content-Security-Policy", value: policy},
      {key: "X-Frame-Options", value: "DENY"},
      {key: "X-Content-Type-Options", value: "nosniff"},
      {key: "Referrer-Policy", value: "no-referrer"},
    ]}, ...["/sw.js", "/write"].map(source => ({
      source, headers: [{ key: "Cache-Control", value: "no-store" }],
    }))];
  },
  output: "standalone",
  turbopack: { root: fileURLToPath(new URL(".", import.meta.url)) },
};

export default nextConfig;
