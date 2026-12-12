import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Second Voice", short_name: "Second Voice",
    start_url: "/write", scope: "/", display: "standalone", orientation: "any",
    background_color: "#08151c", theme_color: "#003732",
    icons: [
      { src: "/voice-192.png", sizes: "192x192", type: "image/png" },
      { src: "/voice-512.png", sizes: "512x512", type: "image/png" },
      { src: "/voice-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
