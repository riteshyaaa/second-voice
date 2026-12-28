"use client";

import { useEffect, useState } from "react";
import { api, loggedIn } from "@/lib/api";

export default function NewWorkshop() {
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!loggedIn()) {
      window.location.replace("/login");
      return;
    }
    let current = true;
    async function open() {
      try {
        // The API may be on a separate hostname, or another tab may have created a workshop.
        const sessions = (await api.sessions()) as { id: number }[];
        if (!current) return;
        if (sessions.length > 0) {
          window.location.replace(`/communicate/${sessions[0].id}`);
          return;
        }
        const prefs = (await api.prefs()) as { preferred_language?: string };
        if (!current) return;
        const created = (await api.createSession(
          `Session ${new Date().toLocaleString()}`,
          prefs.preferred_language || "en",
        )) as { id: number };
        if (current) window.location.replace(`/communicate/${created.id}`);
      } catch {
        if (current) setFailed(true);
      }
    }
    void open();
    return () => { current = false; };
  }, []);

  return (
    <div className="shell stack">
      <h1>Communicate</h1>
      {failed ? <>
        <p role="alert">Could not start your workshop. Try again in a moment.</p>
        <a href="/communicate">Try again</a>
      </> : <p role="status">Opening your workshop…</p>}
      <a href="/write">Write offline</a>
      <noscript>Enable JavaScript to start your workshop.</noscript>
    </div>
  );
}
