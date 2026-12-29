"use client";
import { useContext, useEffect, useRef, useState } from "react";
import { WorkshopMic } from "@/components/WorkshopLayout";
import Link from "next/link";
import RequireAuth from "@/components/RequireAuth";
import { api } from "@/lib/api";
import { Recorder, toWav16kBlob, type RecState } from "@/lib/audio";

type Sample = { id: number; reference_text: string; language: string; status: string; training_consent: boolean };
const prompts: Record<string, string[]> = {
  en: ["Please give me some time", "I need water", "Please call my family"],
  hi: ["मुझे थोड़ा समय दीजिए", "मुझे पानी चाहिए", "मेरे परिवार को बुलाइए"],
  hinglish: ["Please मुझे थोड़ा time दीजिए", "मुझे water चाहिए"],
};
export default function Calibration() {
  const workshopMic = useContext(WorkshopMic);
  const recorder = useRef<Recorder | null>(null);
  const generation = useRef(0);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [state, setState] = useState<RecState>("idle");
  const [busy, setBusy] = useState(false);
  const [saving, setSaving] = useState(false);
  const [blob, setBlob] = useState<Blob | null>(null);
  const [url, setUrl] = useState("");
  const [language, setLanguage] = useState("en");
  const [prompt, setPrompt] = useState(prompts.en[0]);
  const [reference, setReference] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [storage, setStorage] = useState(false);
  const [training, setTraining] = useState(false);
  const [samples, setSamples] = useState<Sample[]>([]);
  const [message, setMessage] = useState("");
  const pending = useRef<{ session: number; audio: number } | null>(null);
  async function refresh() { const data = await api.calibration() as { samples: Sample[] }; setSamples(data.samples); }
  useEffect(() => {
    refresh().catch(e => setMessage(e.message));
    return () => { generation.current++; recorder.current?.cancel(); if (timer.current) clearTimeout(timer.current); };
  }, []);
  useEffect(() => {
    if (!blob) { setUrl(""); return; }
    const next = URL.createObjectURL(blob); setUrl(next);
    return () => URL.revokeObjectURL(next);
  }, [blob]);
  function cancel() {
    generation.current++; recorder.current?.cancel();
    if (timer.current) clearTimeout(timer.current);
    setState("idle"); setBlob(null); setConfirmed(false); setBusy(false); setMessage("Unsaved recording discarded.");
  }
  async function stop() {
    if (timer.current) clearTimeout(timer.current);
    const current = generation.current;
    setBusy(true);
    try {
      const raw = await recorder.current!.stop();
      const wav = await toWav16kBlob(raw);
      if (generation.current === current) { setBlob(wav); setState("idle"); setConfirmed(false); }
    } catch (e) { if (generation.current === current) { setMessage("Could not read this recording. Try recording again."); setState("idle"); } }
    finally { if (generation.current === current) setBusy(false); }
  }
  async function start() {
    const current = ++generation.current;
    setBusy(true); setBlob(null); setConfirmed(false); setMessage("");
    recorder.current = new Recorder();
    try {
      await recorder.current.start(() => {
        if (current !== generation.current) return;
        cancel();
        setMessage("Microphone disconnected. Reconnect and record again when ready.");
      });
      if (generation.current !== current) return;
      setState("recording");
      timer.current = setTimeout(() => { void stop(); }, 55000);
    } catch (e) { if (generation.current === current) setMessage("Microphone unavailable. Check browser permission or type instead."); }
    finally { if (generation.current === current) setBusy(false); }
  }
  async function save() {
    if (!blob || !storage || !confirmed || !reference.trim()) return;
    setBusy(true); setSaving(true); setMessage("");
    try {
      if (!pending.current) {
        const session = await api.createSession("Optional calibration", language) as { id: number };
        const audio = await api.uploadAudio(session.id, blob, storage) as { audio_id: number };
        pending.current = { session: session.id, audio: audio.audio_id };
      }
      await api.saveCalibration({ audio_id: pending.current.audio, prompt_text: prompt, reference_text: reference,
        language, storage_consent: storage, reference_confirmed: confirmed, training_consent: training });
      pending.current = null; setBlob(null); setReference(""); setConfirmed(false); setTraining(false);
      await refresh(); setMessage("Reference saved. You can return later. No acoustic training has occurred.");
    } catch (e) {
      let cleanup = "";
      if (pending.current) {
        try { await api.revokeAudioStorage(pending.current.session, pending.current.audio); pending.current = null; }
        catch { cleanup = " Recording cleanup failed. Use Remove pending recording below or revoke it in session history."; }
      }
      setMessage((e as Error).message + cleanup);
    } finally { setBusy(false); setSaving(false); }
  }
  return <RequireAuth><div className="shell calibration space-y-5">
    <h1 className="tool-heading text-3xl">Optional speaker <em>calibration</em></h1>
    <p>Record a short phrase and listen back. You can save the recording with the words you actually said. Saving a reference does not train a model or guarantee better recognition.</p>
    <Link className="underline" href="/communicate">Communicate without calibration</Link>
    <p>Immediate communication, optional recording storage, personal training and research are separate choices. This screen never enrolls you in research. There are no reminders or required recording counts.</p>
    <fieldset disabled={busy || state !== "idle"} className="space-y-3">
      <label className="block">Language<select className="block border rounded p-3" value={language} onChange={e => { setLanguage(e.target.value); setPrompt(prompts[e.target.value][0]); setConfirmed(false); }}><option value="en">English</option><option value="hi">Hindi</option><option value="hinglish">Hinglish</option></select></label>
      <label className="block">Everyday prompt<select className="block border rounded p-3" value={prompts[language].includes(prompt) ? prompt : ""} onChange={e => setPrompt(e.target.value)}><option value="">My own words</option>{prompts[language].map(p => <option key={p}>{p}</option>)}</select></label>
      <label className="block">Words you choose to record<input className="block border rounded p-3 w-full" maxLength={500} value={prompt} onChange={e => setPrompt(e.target.value)} /></label>
    </fieldset>
    <p role="status">Recording: {state}. Stop whenever you’re ready. Recording ends automatically before one minute.</p>
    <div className="flex flex-wrap gap-3">
      <button className="btn-big action" disabled={workshopMic || busy || state !== "idle" || !!pending.current} onClick={start}>Record phrase</button>
      {state === "recording" && <button className="btn-big border" disabled={busy} onClick={() => { recorder.current?.pause(); setState("paused"); }}>Pause</button>}
      {state === "paused" && <button className="btn-big border" disabled={busy} onClick={() => { recorder.current?.resume(); setState("recording"); }}>Resume</button>}
      {state !== "idle" && <button className="btn-big border" disabled={busy} onClick={stop}>Stop and review</button>}
      <button className="btn-big border" disabled={saving} onClick={cancel}>Discard unsaved recording</button>
    </div>
    {url && <audio aria-label="Review your recording" controls src={url} />}
    <fieldset disabled={busy || state !== "idle"} className="space-y-3">
      <label className="block">What I actually said<textarea maxLength={500} className="block border rounded p-3 w-full" value={reference} onChange={e => { setReference(e.target.value); setConfirmed(false); }} /></label>
      <label className="flex gap-3 min-h-12 items-center"><input type="checkbox" checked={confirmed} onChange={e => setConfirmed(e.target.checked)} />I have reviewed the recording and confirm this reference text.</label>
      <label className="flex gap-3 min-h-12 items-center"><input type="checkbox" checked={storage} onChange={e => { setStorage(e.target.checked); if (!e.target.checked) setTraining(false); }} />Keep this recording and reference under my account retention policy so I can return later.</label>
      <label className="flex gap-3 min-h-12 items-center"><input type="checkbox" checked={training} disabled={!storage} onChange={e => setTraining(e.target.checked)} />Separately allow this sample for future personal model training. I can withdraw this permission below.</label>
      <button className="btn-big border" disabled={!blob || !storage || !confirmed || !reference.trim()} onClick={save}>Save confirmed reference</button>
    </fieldset>
    <p role="status" aria-live="polite">{message}</p>
    {pending.current && <button className="btn-big border" disabled={busy} onClick={async () => { const p = pending.current; if (!p) return; try { await api.revokeAudioStorage(p.session, p.audio); pending.current = null; setMessage("Pending recording removed."); } catch (e) { setMessage((e as Error).message); } }}>Remove pending recording</button>}
    <h2 className="text-2xl">Saved progress: {samples.filter(s => s.status === "recorded").length} references</h2>
    <p>Saved samples remain available here after you return. Unsaved recordings are discarded when you leave. Removing a sample deletes its retained original and derivatives; separate communication transcripts remain.</p>
    <ul className="space-y-3">{samples.map(s => <li key={s.id} className="card space-y-2">
      <p>{s.reference_text || "Reference removed"} ({s.language}, {s.status})</p>
      <p>Training permission: {s.training_consent ? "granted" : "not granted"}. No acoustic model trained.</p>
      {s.training_consent && <button className="btn-big border" disabled={busy} onClick={async () => { setBusy(true); try { await api.calibrationConsent(s.id, false); await refresh(); setMessage("Training permission withdrawn. Stored recording remains until you remove it or retention expires."); } catch (e) { setMessage((e as Error).message); } finally { setBusy(false); } }}>Withdraw training permission for sample {s.id}</button>}
      <button className="btn-big border" disabled={busy} onClick={async () => { setBusy(true); try { await api.deleteCalibration(s.id); await refresh(); setMessage("Sample and retained recording removed."); } catch (e) { setMessage((e as Error).message); } finally { setBusy(false); } }}>Remove sample {s.id} and recording</button>
    </li>)}</ul>
  </div></RequireAuth>;
}
