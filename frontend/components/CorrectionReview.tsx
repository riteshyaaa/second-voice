"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
type Correction = { id: number; original_text: string; corrected_text: string; provenance: string };
export default function CorrectionReview({ onChange }: { onChange?: () => void }) {
  const [rows, setRows] = useState<Correction[]>([]);
  const [edit, setEdit] = useState<number | null>(null);
  const [text, setText] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  async function refresh() { const r = await api.review() as { corrections: Correction[] }; setRows(r.corrections); }
  useEffect(() => { refresh().catch(e => setMessage(e.message)); }, []);
  async function change(id: number, remove: boolean) {
    setBusy(true);
    try { if (remove) await api.deleteCorrection(id); else await api.editCorrection(id, text); await refresh(); onChange?.(); setEdit(null); setMessage(remove ? "Correction and derived learning events removed." : "Correction updated."); }
    catch (e) { setMessage((e as Error).message); }
    finally { setBusy(false); }
  }
  return <section className="card space-y-3">
    <h2 className="text-2xl">Review saved corrections</h2>
    <p>Removing a correction stops this source from influencing future suggestions. Separate approved history and other matching corrections remain; turn off history use to exclude it.</p>
    {rows.map(c => <div className="border rounded p-3 space-y-2" key={c.id}>
      <p>{c.original_text} → {c.corrected_text} ({c.provenance})</p>
      {edit === c.id ? <><label className="block">Confirmed correction text<input className="w-full border rounded p-3" maxLength={5000} value={text} onChange={e => setText(e.target.value)} /></label>
        <button className="btn-big border" disabled={busy || !text.trim()} onClick={() => change(c.id, false)}>Confirm correction edit</button>
        <button className="btn-big border" onClick={() => setEdit(null)}>Cancel correction edit</button></> :
        <button className="btn-big border" onClick={() => { setEdit(c.id); setText(c.corrected_text); }}>Edit correction {c.id}</button>}
      <button className="btn-big border" disabled={busy} onClick={() => change(c.id, true)}>Remove correction {c.id}</button>
    </div>)}
    {!rows.length && <p>No saved corrections.</p>}
    <p role="status">{message}</p>
  </section>;
}
