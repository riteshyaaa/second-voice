import { fileURLToPath } from "node:url";

/** @type {import('next').NextConfig} */
const nextConfig = {
  async headers() {
    return ["/sw.js", "/write"].map(source => ({
      source, headers: [{ key: "Cache-Control", value: "no-store" }],
    }));
  },
  output: "standalone",
  turbopack: { root: fileURLToPath(new URL(".", import.meta.url)) },
};

export default nextConfig;
