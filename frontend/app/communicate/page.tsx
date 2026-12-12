"use client";
import RequireAuth from "@/components/RequireAuth";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

/** The workshop is the home screen: open the latest session, or start one. */
export default function CommunicateHome() {
  const [failed, setFailed] = useState(false);
  const router = useRouter();
  useEffect(() => {
    (async () => {
      try {
        const sessions = (await api.sessions()) as { id: number }[];
        if (sessions && sessions.length > 0) {
          router.replace(`/communicate/${sessions[0].id}`);
          return;
        }
      } catch {}
      try {
        const prefs = (await api.prefs()) as { preferred_language?: string };
        const s = (await api.createSession(
          `Session ${new Date().toLocaleString()}`,
          (prefs as { preferred_language?: string }).preferred_language || "en",
        )) as { id: number };
        router.replace(`/communicate/${s.id}`);
      } catch {
        setFailed(true);
      }
    })();
  }, [router]);
  return (
    <RequireAuth>
      {failed ? <div className="shell stack"><h1>Connection unavailable</h1>
        <p role="alert">Could not open your messages. Check your connection or type here to show your words.</p>
        <label>Show a written message<textarea className="message" rows={5}/></label>
        <button onClick={() => location.reload()}>Retry</button><Link href="/board">Communication board</Link>
      </div> : <p role="status">Opening communication…</p>}
    </RequireAuth>
  );
}
