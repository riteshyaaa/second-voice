"use client";
import { Icon } from "@/components/Brand";

import RequireAuth from "@/components/RequireAuth";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";

type Confirmed = { id: number; language: string; text: string; source: string };

function ConfirmedMessages() {
  const [items, setItems] = useState<Confirmed[]>([]);
  const [before, setBefore] = useState<number | null>();
  const [state, setState] = useState<"loading" | "error" | "ready">("loading");
  async function load(cursor?: number) {
    setState("loading");
    try {
      const page = await api.messages(cursor) as { items: Confirmed[]; next_before: number | null };
      setItems(prev => cursor ? [...prev, ...page.items] : page.items);
      setBefore(page.next_before);
      setState("ready");
    } catch { setState("error"); }
  }
  useEffect(() => { void load(); }, []);
  return <section className="card stack" aria-label="Confirmed messages">
    <h2 className="font-serif text-2xl">Confirmed messages</h2>
    <ul className="space-y-2">
      {items.map(m => <li key={m.id} className="break-words">
        <span>{m.source} · {m.language}</span>
        <p className="text-lg whitespace-pre-wrap">{m.text}</p>
      </li>)}
    </ul>
    <p role="status">{state === "error" ? "Could not load confirmed messages." :
      state === "loading" ? "Loading messages…" : !items.length ? "No messages confirmed yet." : ""}</p>
    {state !== "loading" && (before || state === "error") &&
      <button onClick={() => load(before ?? undefined)}>{state === "error" ? "Retry" : "Older messages"}</button>}
  </section>;
}

type S = { id: number; title: string; language: string };

export default function History() {
  const [message, setMessage] = useState("Loading history…");
  const [current, setCurrent] = useState<number | null>(null);
  const selected = useRef(0);
  const [sessions, setSessions] = useState<S[]>([]);
  const [detail, setDetail] = useState<{ stored_audio: { id: number }[]; items: { provider: string; original: string; suggestions: { proposed: string; status: string }[] }[]; approved: { text: string }[] } | null>(null);

  useEffect(() => {
    api.sessions().then((s) => { setSessions(s as S[]); setMessage(""); }).catch(() => setMessage("History unavailable. Check your connection and reload."));
  }, []);

  return (
    <RequireAuth>
    <div className="shell stack history">
      <h1 className="tool-heading">Conversation <em>history</em></h1>
      <ConfirmedMessages />
      <p role="status">{message}</p>
      <div className="grid md:grid-cols-2 gap-4">
        <ul className="space-y-2">
          {sessions.map((s) => (
            <li key={s.id}>
              <button aria-current={current === s.id ? "true" : undefined} className="card w-full text-left text-lg" onClick={async () => {
                setCurrent(s.id);
                const current = ++selected.current;
                setMessage("Loading conversation…");
                setDetail(null);
                try {
                  const result = await api.sessionDetail(s.id);
                  if (current === selected.current) { setDetail(result); setMessage("Conversation loaded."); }
                } catch {
                  if (current === selected.current) setMessage("Conversation unavailable. Select it again to retry.");
                }
              }}>
                <span className="underline">{s.title}</span> <span className="opacity-70 text-base">· {s.language}</span>
              </button>
            </li>
          ))}
          {!message && sessions.length === 0 && <li className="text-lg">No sessions yet. <Link href="/communicate">Open communication</Link></li>}
        </ul>
        <div className="card history-review">
          {!detail ? <div className="empty-history">
            <Icon name="chat"/>
            <p>Choose a conversation to review your words and any edits.</p>
          </div> : (
            <>
              <h2 className="font-serif text-2xl">Audit trail</h2>
              {detail.stored_audio?.map(a => <button key={a.id} onClick={async () => {
                if (current === null) return;
                const version = selected.current;
                try {
                  await api.revokeAudioStorage(current, a.id);
                  if (selected.current !== version) return;
                  setDetail(prev => prev && ({ ...prev, stored_audio: prev.stored_audio.filter(x => x.id !== a.id) }));
                  setMessage("Recording storage revoked. Your transcript remains.");
                } catch {
                  if (selected.current === version) setMessage("Recording could not be removed. Reload and retry.");
                }
              }}>Revoke storage for recording {a.id}</button>)}
              {detail.items.map((it, i) => (
                <div key={i} className="mt-3 border-t pt-2">
                  <p className="text-lg"><strong>{it.provider === "manual-entry" ? "Typed" : "Transcript"}</strong> {it.original}</p>
                  {it.suggestions.map((g, j) => (
                    <p key={j} className="text-lg"><strong>Suggested:</strong> {g.proposed} <em>({g.status})</em></p>
                  ))}
                </div>
              ))}
              <h3 className="mt-3 text-xl font-semibold">Confirmed</h3>
              <ul className="list-disc ml-6 text-lg">{detail.approved.map((a, i) => <li key={i}>{a.text}</li>)}</ul>
            </>
          )}
        </div>
      </div>
      <p><Link className="underline text-lg" href="/communicate">Back to communication</Link></p>
    </div>
    </RequireAuth>
  );
}
