import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Second Voice", short_name: "Second Voice",
    start_url: "/", scope: "/", display: "standalone", orientation: "any",
    background_color: "#ffffff", theme_color: "#0b4e9a",
    icons: [
      { src: "/voice-192.png", sizes: "192x192", type: "image/png" },
      { src: "/voice-512.png", sizes: "512x512", type: "image/png" },
      { src: "/voice-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
