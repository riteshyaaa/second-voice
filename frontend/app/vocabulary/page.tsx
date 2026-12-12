"use client";
import RequireAuth from "@/components/RequireAuth";
import PersonalizationControls from "@/components/PersonalizationControls";
import { useEffect, useState } from "react";
import { playSpeech, usePlayback, stopSpeech } from "@/lib/playback";
import { api } from "@/lib/api";
type V = { id: number; term: string; language: string; category: string; status: string; version: number };
const AAC = ["I need water", "Please wait for me", "I want to say something", "I need a break", "Thank you very much", "Call my caregiver immediately"];
export default function Vocabulary() {
  const [rows, setRows] = useState<V[]>([]);
  const [term, setTerm] = useState("");
  const [variant, setVariant] = useState("");
  const [language, setLanguage] = useState("en");
  const [category, setCategory] = useState("word");
  const [edit, setEdit] = useState<number | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [query, setQuery] = useState("");
  const [staging, setStaging] = useState("I want to say something");
  const playback = usePlayback(staging);
  async function refresh() { setRows(await api.vocab() as V[]); }
  useEffect(() => { refresh().catch(e => setMessage(e.message)); }, []);
  async function save() {
    setBusy(true); setMessage("");
    try {
      if (edit !== null) await api.editVocab(edit, { term, language, category, status: "approved" });
      else await api.addVocab(term, language, category);
      if (variant.trim()) {
        try { await api.addCorrection(variant, term); }
        catch (e) { await refresh(); setMessage(`Word saved; spelling variant was not saved: ${(e as Error).message}`); return; }
      }
      setTerm(""); setVariant(""); setEdit(null); await refresh(); setMessage("Saved your approved wording.");
    } catch (e) { setMessage((e as Error).message); }
    finally { setBusy(false); }
  }
  return <RequireAuth><div className="shell max-w-3xl space-y-6">
    <h1 className="text-3xl">Personal vocabulary</h1>
    <PersonalizationControls />
    <section className="card space-y-3" aria-label="Direct communication">
      <h2 className="text-2xl">Say a phrase</h2><p>These are standard communication shortcuts, not learned words.</p>
      <div className="flex flex-wrap gap-2">{AAC.map(text => <button className="btn-big border" key={text} onClick={() => setStaging(text)}>{text}</button>)}</div>
      <label className="block">Your message<textarea className="w-full border rounded p-3" value={staging} onChange={e => setStaging(e.target.value)} /></label>
      <p>Confirming saves these words in your account and requests local speech.</p>
      <button className="btn-big border" onClick={() => playSpeech(signal =>
        api.authored(staging, /[\u0900-\u097F]/.test(staging) ? "hi" : "en", signal), playback.report)}
        disabled={!staging.trim() || playback.busy}>Confirm and speak this message</button>
      <button className="btn-big border" onClick={stopSpeech}>Stop</button>
      <span role="status">{playback.status}</span>
    </section>
    <section className="card space-y-3">
      <h2 className="text-2xl">{edit === null ? "Add approved vocabulary" : "Edit vocabulary"}</h2>
      <label className="block">Word, name, place or phrase<input maxLength={200} className="block w-full border rounded p-3" value={term} onChange={e => setTerm(e.target.value)} /></label>
      <label className="block">Language<select className="block border rounded p-3" value={language} onChange={e => setLanguage(e.target.value)}><option value="en">English</option><option value="hi">Hindi</option><option value="hinglish">Hinglish</option></select></label>
      <label className="block">Category<select className="block border rounded p-3" value={category} onChange={e => setCategory(e.target.value)}>{["word", "name", "place", "phrase"].map(c => <option key={c}>{c}</option>)}</select></label>
      <label className="block">Optional recognition spelling to correct<input maxLength={200} className="block w-full border rounded p-3" value={variant} onChange={e => setVariant(e.target.value)} /></label>
      <p>A spelling variant is a text hint, not a learned sound. Review or remove it in your correction history.</p>
      <button className="btn-big border" disabled={busy || !term.trim()} onClick={save}>Confirm and save wording</button>
      {edit !== null && <button className="btn-big border" onClick={() => { setEdit(null); setTerm(""); setVariant(""); }}>Cancel edit</button>}
    </section>
    <p role="status" aria-live="polite">{message}</p>
    <label className="block">Search saved vocabulary<input className="block w-full border rounded p-3" value={query} onChange={e => setQuery(e.target.value)} /></label>
    <ul className="space-y-3">{rows.filter(r => r.term.toLowerCase().includes(query.toLowerCase())).map(r => <li key={r.id} className="card">
      <p>{r.term} ({r.language}, {r.status}, revision {r.version})</p>
      <button className="btn-big border" onClick={() => { setEdit(r.id); setTerm(r.term); setLanguage(r.language); setCategory(r.category); }}>Edit {r.term}</button>
      <button className="btn-big border" disabled={busy} onClick={async () => { setBusy(true); try { await api.delVocab(r.id); await refresh(); setMessage("Vocabulary and revision snapshots removed. Separately saved corrections and phrases remain reviewable in learning history."); } catch (e) { setMessage((e as Error).message); } finally { setBusy(false); } }}>Remove {r.term}</button>
    </li>)}</ul>
    {!rows.length && <p>No saved vocabulary yet.</p>}
    <button className="btn-big border" onClick={async () => { try { const data = await api.exportData(); const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" })); const a = document.createElement("a"); a.href = url; a.download = "secondvoice-profile.json"; a.click(); URL.revokeObjectURL(url); setMessage("Export downloaded."); } catch (e) { setMessage((e as Error).message); } }}>Export my data</button>
  </div></RequireAuth>;
}
