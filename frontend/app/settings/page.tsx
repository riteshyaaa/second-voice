"use client";
import RequireAuth from "@/components/RequireAuth";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, setToken } from "@/lib/api";

export default function Settings() {
  const router = useRouter();
  const [prefs, setPrefs] = useState<Record<string, string | number | boolean>>({ font_scale: 1.25 });
  const [msg, setMsg] = useState("");
  const [font, setFont] = useState("large");
  const [contrast, setContrast] = useState(false);
  const [motion, setMotion] = useState(true);
  const [speed, setSpeed] = useState(0.95);
  const [wizard, setWizard] = useState(false);
  const [step, setStep] = useState(1);
  const [consent, setConsent] = useState(false);

  useEffect(() => {
    api.prefs().then((p) => {
      const loaded = p as Record<string, string | number | boolean>;
      setPrefs(loaded);
      const scale = Number(loaded.font_scale ?? 1);
      setFont(scale >= 1.4 ? "xlarge" : scale >= 1.25 ? "large" : scale >= 1.12 ? "medium" : "standard");
      setContrast(Boolean(loaded.high_contrast));
      setMotion(!Boolean(loaded.reduced_motion));
      setSpeed(Number(loaded.tts_speed ?? 1));
      document.documentElement.style.setProperty("--font-scale", String(scale));
      document.documentElement.classList.toggle("high-contrast", Boolean(loaded.high_contrast));
      document.documentElement.classList.toggle("reduced-motion", Boolean(loaded.reduced_motion));
    }).catch(() => setMsg("Could not load saved settings."));
  }, []);

  async function save(patch: Record<string, string | number | boolean>) {
    const next = { ...prefs, ...patch };
    try {
      await api.patchPrefs(patch);
      setPrefs(next);
      document.documentElement.style.setProperty("--font-scale", String(next.font_scale ?? 1));
      setMsg("Saved.");
    } catch {
      setMsg("Could not save this setting. Please try again.");
    }
  }

  const scaleMap: Record<string, string> = { standard: "Standard (100%)", medium: "Medium (112%)", large: "Large (125%)", xlarge: "Extra Large (140%)" };

  return (
    <RequireAuth>
    <div className="w-full px-margin py-space-xl flex flex-col gap-space-xl max-w-7xl mx-auto">
      <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-space-lg">
        <div className="max-w-2xl">
          <div className="flex items-center gap-space-sm text-primary font-label-md text-label-md uppercase"><span className="w-2 h-2 rounded-full bg-primary" />Communication preferences</div>
          <h1 className="font-display-lg text-display-lg font-bold text-on-surface">Settings &amp; Sovereignty</h1>
          <p className="font-body-lg text-body-lg text-on-surface-variant">Adjust display, language and speech preferences. Recording storage consent is chosen for each recording in the communication workspace.</p>
        </div>
        <button onClick={() => { setWizard(true); setStep(1); }} className="min-h-[56px] px-space-lg rounded-full bg-primary text-on-primary font-semibold flex items-center gap-2"><span className="material-symbols-outlined text-[22px]" aria-hidden>play_circle</span>View onboarding preview</button>
      </div>
      {msg && <p role="status" className="text-primary">{msg}</p>}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-gutter">
        {[["verified_user", "Recording choice", "Consent per recording", "Request-only processing is available"], ["accessibility_new", "Text size", "Adjustable display", "Browser zoom is also supported"], ["translate", "Language", "English, Hindi and Hinglish", "Availability depends on the selected provider"]].map(([icon, k, v, s]) => (
          <div key={k} className="bg-surface-container rounded-xl p-space-lg flex items-center gap-space-md"><span className="material-symbols-outlined text-[28px] text-primary">{icon}</span><div><div className="font-label-sm text-label-sm uppercase text-on-surface-variant font-semibold">{k}</div><div className="font-headline-sm text-headline-sm font-semibold text-on-surface">{v}</div><div className="font-body-sm text-body-sm text-secondary">{s}</div></div></div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-gutter">
        <div className="lg:col-span-7 flex flex-col gap-space-xl">
          <div className="bg-surface-container rounded-xl p-space-xl flex flex-col gap-space-lg">
            <div className="flex items-center justify-between"><h2 className="font-headline-md text-headline-md font-semibold flex items-center gap-2"><span className="material-symbols-outlined text-primary">tune</span>Ergonomic &amp; Visual Suite</h2><span className="px-space-sm py-space-xs rounded-full bg-surface-container-high text-primary font-label-sm text-label-sm">High Priority</span></div>
            <div className="flex flex-col gap-space-sm">
              <label className="font-label-lg text-label-lg flex justify-between"><span>Dynamic Font Scale</span><span className="text-primary font-body-sm text-body-sm">{scaleMap[font]}</span></label>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-space-xs bg-surface-container-low p-space-xs rounded-lg" role="group" aria-label="Font scale">
                {Object.keys(scaleMap).map((k) => (
                  <button key={k} aria-pressed={font === k} onClick={() => { setFont(k); save({ font_scale: k === "standard" ? 1 : k === "medium" ? 1.12 : k === "large" ? 1.25 : 1.4 }); }} className={`min-h-[48px] rounded-lg font-label-md text-label-md capitalize ${font === k ? "bg-surface-container-highest text-primary font-semibold" : "text-on-surface-variant hover:text-on-surface"}`}>{k === "xlarge" ? "Extra Large" : k}</button>
                ))}
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-space-sm">
              <p className="col-span-full text-on-surface-variant">Controls use generous touch targets. Browser zoom and the text size setting can enlarge the interface further.</p>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-space-md">
              <div className="bg-surface-container-low rounded-xl p-space-md flex items-center justify-between"><div><div className="font-semibold">High Contrast Mode</div><div className="text-sm opacity-70">Increase visual contrast</div></div>
                <button role="switch" aria-label="High contrast mode" aria-checked={contrast} onClick={() => { setContrast(!contrast); save({ high_contrast: !contrast }); document.documentElement.classList.toggle("high-contrast", !contrast); }} className="w-14 h-8 rounded-full bg-surface-container-highest"><span className={`block w-6 h-6 rounded-full bg-white transition-all ${contrast ? "translate-x-7 bg-primary" : ""}`} /></button></div>
              <div className="bg-surface-container-low rounded-xl p-space-md flex items-center justify-between"><div><div className="font-semibold">Motion Dynamics</div><div className="text-sm text-secondary">{motion ? "Default Smooth Waves" : "Reduced Motion (Flat)"}</div></div>
                <button role="switch" aria-label="Motion effects" aria-checked={motion} onClick={() => { setMotion(!motion); save({ reduced_motion: motion }); document.documentElement.classList.toggle("reduced-motion", motion); }} className={`w-14 h-8 rounded-full ${motion ? "bg-primary-container" : "bg-surface-container-highest"}`}><span className="block w-6 h-6 rounded-full bg-white" /></button></div>
            </div>
            <div className="bg-surface-container-lowest rounded-xl p-space-md">
              <span className="font-label-sm text-label-sm uppercase text-secondary font-semibold">Acoustic Feedback Canvas</span>
              <div className="h-16 flex items-center justify-center gap-1.5" aria-hidden>{[4, 8, 12, 7, 10, 14, 9, 5, 8, 12, 6, 3].map((h, i) => <span key={i} className="w-1.5 bg-primary rounded-full" style={{ height: motion ? `${h * 3}px` : "6px" }} />)}</div>
            </div>
          </div>

          <div className="bg-surface-container rounded-xl p-space-xl flex flex-col gap-space-lg">
            <div className="flex items-center justify-between"><h2 className="font-headline-md font-semibold flex items-center gap-2"><span className="material-symbols-outlined text-primary">record_voice_over</span>Speech Synthesis Engine</h2>
              <span className="text-sm text-on-surface-variant">Choose and test speech in the communication workspace.</span></div>
            <p className="text-sm text-on-surface-variant">Available voices depend on your configured speech provider. Choose and preview a voice in the communication workspace.</p>
            <div className="grid grid-cols-1 gap-space-lg">
              <label className="flex flex-col gap-1">Speech Cadence (Speed) <span className="text-primary font-semibold">{speed.toFixed(2)}x</span><input type="range" min={0.5} max={1.5} step={0.05} value={speed} onChange={(e) => { setSpeed(Number(e.target.value)); save({ tts_speed: Number(e.target.value) }); }} className="w-full accent-primary" /></label>
            </div>
          </div>
        </div>

        <div className="lg:col-span-5 flex flex-col gap-space-xl">
          <div className="bg-surface-container rounded-xl p-space-xl flex flex-col gap-space-lg">
            <h2 className="font-headline-md font-semibold flex items-center gap-2"><span className="material-symbols-outlined text-primary">language</span>Multilingual &amp; Script Engine</h2>
            <div className="grid grid-cols-2 gap-space-sm" role="radiogroup" aria-label="Input detection">
              {[["auto", "Auto-Detect", "Phoneme auto-sync"], ["hinglish", "Hinglish Hybrid", "Code-switching mode"]].map(([v, l, s]) => (
                <button key={v} onClick={() => save({ preferred_language: v, output_language: v })} className={`p-space-md rounded-xl text-left ${prefs.preferred_language === v || (v === "auto" && !prefs.preferred_language) ? "bg-secondary-container" : "bg-surface-container-low"}`}><div className="font-semibold">{l}</div><div className="text-sm opacity-70">{s}</div></button>
              ))}
            </div>
            <div className="flex flex-col gap-space-xs bg-surface-container-low p-space-sm rounded-xl">
              <button onClick={() => save({ script: "native" })} className={`w-full min-h-[52px] p-space-sm px-space-md rounded-lg text-left ${prefs.script !== "roman" ? "bg-surface-container-highest" : ""}`}><span className="font-semibold text-primary">Devanagari Preferred (देवनागरी)</span><p className="text-sm">&quot;माझे नाव राहुल आहे · मुझे पानी चाहिए&quot;</p></button>
              <button onClick={() => save({ script: "roman" })} className="w-full min-h-[52px] p-space-sm px-space-md rounded-lg text-left"><span className="font-semibold opacity-70">Roman Transliteration</span><p className="text-sm opacity-70">&quot;Majhe naav Rahul aahe · Mujhe paani chahiye&quot;</p></button>
            </div>
          </div>
          <div className="bg-surface-container rounded-xl p-space-xl flex flex-col gap-space-lg">
            <h2 className="font-headline-md font-semibold flex items-center gap-2"><span className="material-symbols-outlined text-primary">lock_person</span>Data Sovereignty &amp; Privacy</h2>
            <p className="p-space-md rounded-xl bg-secondary-container">Recordings are processed for transcription without retaining the audio unless you select storage consent for that recording. Stored recordings can be revoked in the communication workspace. Transcripts and confirmed messages remain in session history until you delete your account.</p>
            <div className="flex flex-wrap gap-2">
              <button onClick={() => api.exportData().then((d) => { const blob = new Blob([JSON.stringify(d, null, 2)], { type: "application/json" }); const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "secondvoice-data.json"; a.click(); })} className="h-12 px-space-md rounded-xl bg-surface-container-high font-semibold">Export my data</button>
              <button onClick={async () => {
                if (!confirm("Delete ALL your data? This cannot be undone.")) return;
                try {
                  await api.deleteData();
                  sessionStorage.removeItem("sv_pending_audio");
                  setToken(null);
                  router.push("/");
                } catch (error) {
                  setMsg(error instanceof Error ? `Account deletion failed: ${error.message}` : "Account deletion failed. Please retry.");
                }
              }} className="h-12 px-space-md rounded-xl border border-error text-error font-semibold">Delete all my data</button>
            </div>
          </div>
        </div>
      </div>

      <div className="w-full bg-surface-container-low rounded-xl p-space-xl flex flex-col md:flex-row items-center justify-between gap-space-lg">
        <div><h3 className="font-headline-sm font-semibold">Human Agency Guarantee</h3><p className="font-body-md opacity-80"><strong>AI suggests. You decide.</strong> Second Voice is an expressive communication instrument, <span className="text-secondary font-semibold">never a medical diagnostic tool</span>.</p></div>
        <span className="font-label-sm text-label-sm text-secondary px-space-md py-space-sm rounded-full bg-secondary-container font-semibold">Assisted Autonomy</span>
      </div>

      {wizard && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-space-md bg-surface-container-lowest/80 backdrop-blur-md" role="dialog" aria-modal="true" aria-label="Onboarding preview">
          <div className="bg-surface-container max-w-3xl w-full rounded-xl overflow-hidden max-h-[90vh] flex flex-col">
            <div className="p-space-lg bg-surface-container-high flex items-center justify-between">
              <span className="font-headline-sm font-bold">Second Voice Guided Onboarding — Step {step} of 5</span>
              <button aria-label="Close" onClick={() => setWizard(false)} className="w-10 h-10 rounded-full hover:bg-surface-container flex items-center justify-center"><span className="material-symbols-outlined">close</span></button>
            </div>
            <div className="grid grid-cols-5 gap-1 h-2 m-4">{[1, 2, 3, 4, 5].map((i) => <div key={i} className={`h-full rounded-full ${i <= step ? "bg-primary" : "bg-surface-container-highest"}`} />)}</div>
            <div className="p-space-xl flex-1 overflow-y-auto">
              {step === 1 && <div><h3 className="font-headline-md font-bold">Select Primary Speech Environment</h3><div className="grid sm:grid-cols-2 gap-3 mt-3">{["English (Indian Cadence)", "Hindi & Hinglish Blend", "Hindi (हिन्दी)", "Non-Vocal / Switch Only"].map((l) => <label key={l} className="p-space-lg rounded-xl bg-surface-container-low flex items-center justify-between cursor-pointer"><span>{l}</span><input type="radio" name="ol" className="w-5 h-5 accent-primary" /></label>)}</div></div>}
              {step === 2 && <div><h3 className="font-headline-md font-bold">Input behavior</h3><p className="opacity-70 mt-1">Eye-gaze dwell and tremor filtering are not available in this build. Use keyboard, touch, microphone or the communication board.</p></div>}
              {step === 3 && <div><h3 className="font-headline-md font-bold">Rapid Personal Phrases</h3><div className="flex flex-wrap gap-2 mt-3">{["Please give me a moment to respond.", "I understand completely.", "कपाळावर दुखत आहे (Headache)"].map((p) => <span key={p} className="px-space-md py-space-sm rounded-full bg-secondary-container">&quot;{p}&quot;</span>)}</div></div>}
              {step === 4 && <div><h3 className="font-headline-md font-bold">Visual Accessibility &amp; Motion</h3><p className="opacity-70 mt-1">Reduced Motion + Expanded 64px Hit Zones available.</p></div>}
              {step === 5 && <div><h3 className="font-headline-md font-bold">Your choices</h3><p className="opacity-70 mt-1">This is an informational preview. It does not enable calibration or record consent. Recording storage and external processing are chosen in the communication workspace.</p><label className="flex items-center gap-3 mt-3 cursor-pointer"><input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="w-6 h-6 accent-primary" /><span className="font-semibold">I understand this preview does not change my consent settings.</span></label></div>}
            </div>
            <div className="p-space-lg bg-surface-container-high flex items-center justify-between">
              <button disabled={step === 1} onClick={() => setStep(step - 1)} className="min-h-[56px] px-space-lg rounded-full disabled:opacity-30">Previous</button>
              <button onClick={() => { if (step < 5) setStep(step + 1); else { setWizard(false); setMsg("Preview closed. No calibration was performed."); } }} className="min-h-[56px] px-space-xl rounded-full bg-primary text-on-primary font-semibold">{step === 5 ? "Close preview" : "Continue"}</button>
            </div>
          </div>
        </div>
      )}
    </div>
    </RequireAuth>
  );
}
