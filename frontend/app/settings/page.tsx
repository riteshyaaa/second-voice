"use client";
import { Icon } from "@/components/Brand";
import RequireAuth from "@/components/RequireAuth";
import Guide from "@/components/Guide";
import { useEffect, useRef, useState } from "react";
import { api, setToken } from "@/lib/api";
import { COMMUNICATION_LANGUAGES } from "@/lib/language";
import { applyDisplay, useLayoutChoices, type Preferences } from "@/lib/display";

export default function Settings() {
  const guide = useRef<HTMLDialogElement>(null);
  const [prefs, setPrefs] = useState<Preferences>({});
  const [ready, setReady] = useState(false);
  const revision = useRef(0);
  const lastSaved = useRef<Preferences>({});
  const queue = useRef(Promise.resolve());
  const active = useRef(true);
  const unsaved = useRef(new Set<string>());
  const [msg, setMsg] = useState("Loading settings…");
  const [privacy, setPrivacy] = useState("");
  const { layout, choose, warning } = useLayoutChoices();

  useEffect(() => {
    active.current = true;
    api
      .prefs()
      .then((p) => {
        setPrefs(p);
        lastSaved.current = p;
        setReady(true);
        setMsg("");
      })
      .catch(() => setMsg("Cannot load account settings. Check your connection and reload."));
    return () => {
      active.current = false;
    };
  }, []);

  function save(patch: Preferences) {
    const version = ++revision.current;
    setPrefs((current) => ({ ...current, ...patch }));
    setMsg("Saving…");
    queue.current = queue.current.then(async () => {
      if (!active.current) return;
      try {
        await api.patchPrefs(patch);
        if (!active.current) return;
        lastSaved.current = { ...lastSaved.current, ...patch };
        applyDisplay(lastSaved.current);
        Object.keys(patch).forEach((key) => unsaved.current.delete(key));
        if (version === revision.current)
          setMsg(unsaved.current.size ? "Some settings could not be saved. Check your choices and retry." : "Saved.");
      } catch {
        Object.keys(patch).forEach((key) => unsaved.current.add(key));
        setMsg("A change could not be saved. Check your choices and retry.");
      } finally {
        if (version === revision.current) setPrefs(lastSaved.current);
      }
    });
  }

  async function exportData() {
    try {
      const data = await api.exportData();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(new Blob([JSON.stringify(data)], { type: "application/json" }));
      link.download = "secondvoice-data.json";
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
      setPrivacy("Download requested. Keep the file private.");
    } catch {
      setPrivacy("Export failed. Check your connection and retry.");
    }
  }

  return (
    <RequireAuth>
      <div className="shell stack preferences">
        <div className="actions">
          <h1 className="tool-heading">Settings</h1>
          <button onClick={() => guide.current?.showModal()}>View onboarding preview</button>
        </div>
        <dialog ref={guide} className="panel" aria-label="Onboarding preview">
          <form method="dialog" className="stack">
            <button>Close</button>
            <Guide />
            <button>Done</button>
          </form>
        </dialog>
        <nav aria-label="Settings sections">
          <a href="#layout"><Icon name="screen"/>Display</a>
          <a href="#preferences"><Icon name="person"/>Account preferences</a>
          <a href="#privacy"><Icon name="key"/>Privacy</a>
        </nav>
        <section className="panel stack" id="layout">
          <div className="layout-heading"><h2>Layout on this browser</h2><span aria-hidden="true">A<em>a</em></span></div>
          <p>Everyone who uses this browser shares these display settings.</p>
          <div className="columns">
            <label>
              Appearance
              <select value={layout.theme} onChange={(e) => choose("theme", e.target.value)}>
                <option value="system">Follow device</option>
                <option value="light">Light</option>
                <option value="dark">Dark</option>
              </select>
            </label>
            <label>
              Spacing
              <select value={layout.spacing} onChange={(e) => choose("spacing", e.target.value)}>
                <option value="normal">Standard</option>
                <option value="compact">Compact</option>
                <option value="roomy">Roomy</option>
              </select>
            </label>
          </div>
          <div className="columns">
            <label>
              <input
                type="checkbox"
                checked={layout.large === "true"}
                onChange={(e) => choose("large", String(e.target.checked))}
              />
              Larger controls
            </label>
            <label>
              <input
                type="checkbox"
                checked={layout.simple === "true"}
                onChange={(e) => choose("simple", String(e.target.checked))}
              />
              Simple communication mode
            </label>
          </div>
          {warning && <p role="alert">{warning}</p>}
        </section>
        <section className="panel stack" id="preferences">
          <h2>Account preferences</h2>
          <p role="status">{msg}</p>
          <fieldset className="stack" aria-label="Display and speech" aria-busy={msg === "Saving…"} disabled={!ready}>
            <div className="display-choices">
              <label>
                Text size
                <select
                  value={Number(prefs.font_scale || 1)}
                  onChange={(e) => save({ font_scale: Number(e.target.value) })}
                >
                  {[100, 112, 125, 140, 160, 200].map((n) => (
                    <option key={n} value={n / 100}>
                      {n}%
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={!!prefs.high_contrast}
                  onChange={(e) => save({ high_contrast: e.target.checked })}
                />
                High contrast (overrides appearance)
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={!!prefs.reduced_motion}
                  onChange={(e) => save({ reduced_motion: e.target.checked })}
                />
                Reduce motion
              </label>
            </div>
            <div className="columns">
              {(["preferred_language", "output_language"] as const).map((key) => (
                <label key={key}>
                  {key === "preferred_language" ? "Recognition language" : "Speech language"}
                  <select
                    value={String(prefs[key] || "en")}
                    onChange={(e) =>
                      save({ [key]: e.target.value, ...(key === "output_language" ? { tts_voice: "" } : {}) })
                    }
                  >
                    {COMMUNICATION_LANGUAGES.filter((l) => key === "preferred_language" || l.id !== "auto").map((l) => (
                      <option key={l.id} value={l.id}>
                        {l.label}
                      </option>
                    ))}
                  </select>
                </label>
              ))}
              <label>
                Writing script
                <select value={String(prefs.script || "mixed")} onChange={(e) => save({ script: e.target.value })}>
                  <option value="native">Devanagari</option>
                  <option value="roman">Roman</option>
                  <option value="mixed">Mixed</option>
                </select>
              </label>
              <label>
                Speaking speed
                <select
                  value={Number(prefs.tts_speed || 1)}
                  onChange={(e) => save({ tts_speed: Number(e.target.value) })}
                >
                  {Array.from({ length: 31 }, (_, i) => (50 + i * 5) / 100).map((n) => (
                    <option key={n} value={n}>
                      {n}×
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <p>
              Script is a preference only. Hinglish recognition uses automatic detection. Hindi and mixed pronunciation
              are unverified. Choose and preview available voices in Communicate.
            </p>
          </fieldset>
        </section>
        <section className="panel stack" id="privacy">
          <h2>Privacy</h2>
          <p>
            Choose storage for each recording in Communicate. You can revoke it there. Transcripts and confirmed
            messages remain in history until account deletion.
          </p>
          <button onClick={exportData}>Export my data</button>
          <details>
            <summary>Account deletion</summary>
            <button
              className="text-error mt-4"
              onClick={async () => {
                if (!confirm("Delete your account and all its data? This cannot be undone.")) return;
                try {
                  await api.deleteData();
                  setToken(null);
                  window.location.replace("/");
                } catch {
                  setPrivacy("Account deletion failed. Check your connection and retry.");
                }
              }}
            >
              Delete all my data
            </button>
          </details>
          <p role="status">{privacy}</p>
        </section>
      </div>
    </RequireAuth>
  );
}
