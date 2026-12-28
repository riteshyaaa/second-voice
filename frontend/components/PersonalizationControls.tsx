"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
type Prefs = { use_personalization: boolean; learning_enabled: boolean; cloud_personalization: boolean; use_history: boolean };
export default function PersonalizationControls() {
  const [prefs, setPrefs] = useState<Prefs | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.prefs().then(p => setPrefs(p as Prefs)).catch(e => setMessage(e.message)); }, []);
  async function change(key: keyof Prefs, value: boolean) {
    setBusy(true);
    try { await api.patchPrefs({ [key]: value }); setPrefs(p => p && ({ ...p, [key]: value })); setMessage("Preference saved."); }
    catch (e) { setMessage((e as Error).message); }
    finally { setBusy(false); }
  }
  return <section className="card space-y-3" aria-label="Personalization preferences">
    <h2 className="text-2xl">How saved words are used</h2>
    <p>Saved words and corrections can guide spelling suggestions. They do not train a speech model. You can communicate with personalization and calibration turned off.</p>
    {prefs && (Object.entries({
      use_personalization: "Use my saved contextual profile",
      learning_enabled: "Allow saving corrections I explicitly approve",
      use_history: "Use my approved communication history as context",
      cloud_personalization: "Allow saved words, corrections and relevant phrases in cloud requests I separately permit",
    }) as [keyof Prefs, string][]).map(([key, label]) => <label key={key} className="flex items-center gap-3 min-h-12">
      <input type="checkbox" checked={prefs[key]} disabled={busy} onChange={e => change(key, e.target.checked)} />{label}
    </label>)}
    <p>Turning off profile use keeps baseline recognition available. Turning off learning stops new correction saves. Neither setting grants recording storage, training or research permission.</p>
    <p role="status">{message}</p>
    <div className="flex flex-wrap gap-4"><Link className="underline min-h-12" href="/vocabulary">Review vocabulary</Link><Link className="underline min-h-12" href="/learn">Review corrections</Link><Link className="underline min-h-12" href="/calibration">Optional calibration recordings</Link></div>
  </section>;
}
