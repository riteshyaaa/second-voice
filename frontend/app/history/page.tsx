"use client";
import RequireAuth from "@/components/RequireAuth";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";

type S = { id: number; title: string; language: string };

export default function History() {
  const [message, setMessage] = useState("Loading history…");
  const selected = useRef(0);
  const [sessions, setSessions] = useState<S[]>([]);
  const [detail, setDetail] = useState<{ items: { original: string; suggestions: { proposed: string; status: string }[] }[]; approved: { text: string }[] } | null>(null);

  useEffect(() => {
    api.sessions().then((s) => { setSessions(s as S[]); setMessage(""); }).catch(() => setMessage("History unavailable. Check your connection and reload."));
  }, []);

  return (
    <RequireAuth>
    <div className="shell stack">
      <h1 className="font-serif text-3xl">Conversation history</h1>
      <p role="status">{message}</p>
      <div className="grid md:grid-cols-2 gap-4">
        <ul className="space-y-2">
          {sessions.map((s) => (
            <li key={s.id}>
              <button className="card w-full text-left text-lg" onClick={async () => {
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
          {!message && sessions.length === 0 && <li className="text-lg opacity-70">No sessions yet.</li>}
        </ul>
        <div className="card">
          {!detail ? <p className="text-lg opacity-70">Select a session to see the full audit trail.</p> : (
            <>
              <h2 className="font-serif text-2xl">Audit trail</h2>
              {detail.items.map((it, i) => (
                <div key={i} className="mt-3 border-t pt-2">
                  <p className="text-lg"><strong>Heard:</strong> {it.original}</p>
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
      <p><Link className="underline text-lg" href="/communicate">Back to workshop</Link></p>
    </div>
    </RequireAuth>
  );
}
