"use client";

import { useLayoutEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { WrittenWave, Speaker } from "@/components/Instruments";
import ToolMark from "@/components/ToolMark";
import Walkthrough from "@/components/Walkthrough";
import SoundField from "@/components/SoundField";
import { Icon } from "@/components/Brand";
import { LANG_DATA, type LangKey } from "@/lib/design-system";
import { playSpeech, usePlayback, stopSpeech } from "@/lib/playback";
import { api, loggedIn } from "@/lib/api";
import styles from "./overview.module.css";

const modes = [
  ["mic", "Record", "Speak, then review", "/communicate"],
  ["keys", "Write", "Show a typed message", "/write"],
  ["grid", "Phrase board", "Pick a familiar phrase", "/board"],
] as const;

function Sample() {
  const [confirmed, setConfirmed] = useState(false);
  const [lang, setLang] = useState<LangKey>("english");
  const { status, report, busy } = usePlayback();
  const example = LANG_DATA[lang];

  async function loadExample(signal: AbortSignal) {
    const result = await api.example(lang, signal);
    if (result.confirmed_text !== example.clean) throw new Error("Sample wording changed");
    return result;
  }

  return (
    <section className={styles.demo} id="interactive-demo" aria-labelledby="demo-heading">
      <div className={`frame ${styles.demoLayout}`}>
        <div className={styles.demoIntro}>
          <div>
            <span className={styles.eyebrow}><Icon name="volume" /> Voice demo</span>
            <h2 id="demo-heading">Hear a sample.</h2>
            <p>Choose a language and check the wording before you play the example.</p>
          </div>
          <Speaker playing={status === "Playing"} />
        </div>
        <div className={styles.console}>
          <div className={styles.deck}>
            <div className={styles.languages} role="group" aria-label="Language">
              {(Object.keys(LANG_DATA) as LangKey[]).map((key) => (
                <button key={key} aria-pressed={lang === key} onClick={() => {
                  if (key === lang) return;
                  stopSpeech();
                  report("Idle");
                  setConfirmed(false);
                  setLang(key);
                }}>{LANG_DATA[key].label}</button>
              ))}
            </div>
          </div>
          <div aria-live="polite" aria-atomic="true">
            <div key={lang} className={styles.sample}>
              <div>
                <div className={styles.caption}><Icon name="mic" /> Example input</div>
                <p className={styles.raw} lang={lang === "hindi" ? "hi" : lang === "english" ? "en" : "hi-Latn"}>“{example.raw}”</p>
              </div>
              <div>
                <div className={styles.caption}><Icon name="pen" /> Suggested wording</div>
                <p id="sample-wording" className={styles.phrase} lang={lang === "hindi" || lang === "hinglish" ? "hi" : "en"}>
                  {lang === "hero" ? <><span lang="hi">{example.clean.split(". ")[0]}.</span> {example.clean.split(". ")[1]}</> : example.clean}
                </p>
                {example.translation && <p>{example.translation}</p>}
              </div>
            </div>
          </div>
          <div className={styles.sampleActions}>
            <label>
              <input type="checkbox" aria-describedby="sample-wording" checked={confirmed} onChange={e => {
                if (!e.target.checked) stopSpeech();
                setConfirmed(e.target.checked);
              }} />Confirm this example
            </label>
            <div className={styles.wave} data-playing={status === "Playing"} aria-hidden="true">
              {Array.from({ length:55 }, (_, i) => (
                <span key={i} style={{height:Math.round(6 + Math.abs(18*Math.cos(i*.68)+13*Math.sin(i*.41))), animationDelay:i*-57+"ms"}}/>
              ))}
            </div>
            <button className="action" disabled={!busy && !confirmed}
              onClick={() => busy ? stopSpeech() : confirmed && void playSpeech(loadExample, report)}>
              <Icon name={busy ? "stop" : "volume"} />{busy ? "Stop sample" : "Play example"}
            </button>
          </div>
          <p className={styles.status} role="status">
            {status === "Idle" ? "Playback requires a connection and a matching voice on your device." : status}
          </p>
        </div>
      </div>
    </section>
  );
}

export default function Overview() {
  const router = useRouter();
  const [authed, setAuthed] = useState(false);
  const [opening, setOpening] = useState(false);
  useLayoutEffect(() => {
    const signedIn = loggedIn();
    setAuthed(signedIn);
    // Keep explicit links to the walkthrough, demo and accessibility section usable.
    if (signedIn && !window.location.hash && new URLSearchParams(window.location.search).get("view") !== "overview") {
      setOpening(true);
      router.replace("/communicate");
    }
  }, [router]);
  if (opening) return <p className="shell" role="status">Opening your workspace…</p>;
  const start = (
    <Link className={styles.primary} href={authed ? "/communicate" : "/register"}>
      {authed ? "Open workspace" : "Get started"} <Icon name="northeast" />
    </Link>
  );
  return (
    <div className={`showcase ${styles.overview}`}>
      <section id="overview" className={`frame ${styles.hero}`}>
        <div className={styles.intro}>
          <span className={styles.eyebrow}><Icon name="wave" /> For anyone who finds speaking hard</span>
          <h1>Your words.<br /><em>Your pace.</em></h1>
          <p>Speak, type, or pick a phrase. Check your message, then show it or play it aloud.</p>
          <div className={styles.buttons}>
            {start}
            <a className={styles.secondary} href="#interactive-demo"><Icon name="play" />Try the demo</a>
          </div>
        </div>
        <SoundField />
      </section>
      <nav className={`frame ${styles.modes}`} aria-label="Communication tools">
        {modes.map(([icon, title, summary, href]) => (
          <a key={href} href={href}>
            <span className={styles.symbol}><ToolMark tool={icon}/></span>
            <span><strong>{title}</strong><span>{summary}</span></span>
            <Icon name="northeast" />
          </a>
        ))}
      </nav>
      <Walkthrough />
      <Sample />
      <section id="accessibility" className={styles.access}>
        <div className={`frame ${styles.split}`}>
          <div>
            <span className={styles.eyebrow}><Icon name="access" /> Accessibility</span>
            <h2>Your settings, your choice.</h2>
            <p>Adjust the display and choose which recordings you keep.</p>
          </div>
          <div className={styles.faq}>
            <details>
              <summary><Icon name="settings"/>Can I make the text and controls larger?</summary>
              <p>Sign in to adjust text size, contrast, motion and spacing. You can also choose larger controls or simple mode in <Link href="/settings">Settings</Link>.</p>
            </details>
            <details>
              <summary><Icon name="pen"/>Can I use Second Voice offline?</summary>
              <p>Open <a href="/write">Write offline</a> while connected and check the installation status. Once ready, you can type and show messages offline. Recognition and voice playback require the full app and a connection.</p>
            </details>
            <details>
              <summary><Icon name="key"/>How do I control my data?</summary>
              <p>Recording storage, cloud processing and personalization are separate choices. Review these in your <Link href="/settings">account settings</Link>. Offline writing keeps your words on screen until you clear them or leave.</p>
            </details>
          </div>
        </div>
      </section>
      <section className={styles.closing}>
        <div className="frame">
          <WrittenWave />
          <h2>Type it. Show it.</h2>
          <p>Write a message or use a phrase in English or Hindi. No account required.</p>
          <a className={styles.primary} href="/write"><Icon name="pen" />Write offline</a>
        </div>
      </section>
    </div>
  );
}
