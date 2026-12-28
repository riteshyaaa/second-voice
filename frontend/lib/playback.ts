import { useEffect, useState } from "react";
import { ApiFailure, confirmedSpeechText, pickBrowserVoice, speechLang, type ConfirmedSpeechResponse } from "./api";

type State = "Idle" | "Preparing" | "Synthesizing" | "Ready" | "Playing" | "Paused" | "Completed" | "Cancelled" | "Failed";
type Controls = { voice?: string; rate?: number; pitch?: number; volume?: number; cloud?: boolean };
type Report = (state: State, reason?: string) => void;

export function localVoices(lang: string) {
  if (!["en", "hi", "hinglish"].includes(lang)) return [];
  const prefix = speechLang(lang).slice(0, 2);
  return (window.speechSynthesis?.getVoices() ?? []).filter(v =>
    v.localService === true && v.lang.toLowerCase().split("-")[0] === prefix &&
    v.name.length <= 120 && !!v.name && !/[<>&\x00-\x1f]/.test(v.name));
}

let active: { finish: Report; pause: () => void; resume: () => void } | undefined;
export function stopSpeech() { active?.finish("Cancelled"); }
export function pauseSpeech() { active?.pause(); }
export function resumeSpeech() { active?.resume(); }

export async function playSpeech(load: (signal: AbortSignal) => Promise<ConfirmedSpeechResponse>,
                                 report: Report, options: Controls = {}) {
  stopSpeech();
  if (typeof document !== "undefined") document.querySelectorAll("audio").forEach(player => player.pause());
  const controller = new AbortController();
  let audio: HTMLAudioElement | undefined;
  let audioUrl: string | undefined;
  let utterance: SpeechSynthesisUtterance | undefined;
  const current = () => active === job;
  const fail = (error?: unknown) => {
    if (error instanceof ApiFailure) {
      const messages: Record<number, string> = {
        401: "Your session expired. Sign in again.",
        404: "This message is unavailable. Review and confirm again.",
        409: "Check the selected voice and confirm your message again.",
        422: "Check for speech markup or shorten the message, then confirm again.",
        503: "The local voice could not generate speech. Choose another voice or show the message.",
        504: "Speech took too long. Retry with a shorter message.",
      };
      return finish("Failed", messages[error.status] ?? error.message);
    }
    if (error instanceof DOMException && error.name === "NotAllowedError")
      return finish("Failed", "Allow sound for this site and press Speak again.");
    finish("Failed", "Could not play audio. Check the output device or try another voice.");
  };
  const timer = setTimeout(() => finish("Failed", "Speech timed out. Try again or show the message."), 18000);
  let deadline: ReturnType<typeof setTimeout> | undefined;
  const finish: Report = (state, reason) => {
    if (!current()) return;
    active = undefined;
    clearTimeout(timer);
    clearTimeout(deadline);
    controller.abort();
    if (audio) { audio.pause(); audio.removeAttribute("src"); audio.load(); }
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    if (utterance) window.speechSynthesis.cancel();
    report(state, reason);
  };
  const job = {
    finish,
    pause: () => audio ? audio.pause() : window.speechSynthesis.pause(),
    resume: () => {
      if (audio) void audio.play().catch(fail);
      else window.speechSynthesis.resume();
    },
  };
  active = job;
  report("Preparing");
  const started = () => {
    if (!current()) return;
    clearTimeout(timer);
    deadline ??= setTimeout(() => finish("Failed", "Playback limit reached."), 120000);
    report("Playing");
  };
  try {
    if (options.cloud) report("Synthesizing");
    const response = await load(controller.signal);
    if (!current()) return;
    const text = confirmedSpeechText(response);
    if (response.fallback === true && response.audio_url === "" && !options.cloud) {
      const voices = localVoices(response.confirmed_language);
      const match = options.voice ? voices.find(v => v.name === options.voice)
        : pickBrowserVoice(voices, speechLang(response.confirmed_language));
      if (!match) return finish("Failed", options.voice
        ? "Selected voice unavailable. Choose Automatic under Voice and speed."
        : "No matching voice installed. Install a local voice for the selected language or show the message.");
      utterance = new SpeechSynthesisUtterance(text);
      utterance.voice = match as SpeechSynthesisVoice;
      utterance.lang = match.lang;
      utterance.rate = options.rate ?? 1;
      utterance.pitch = options.pitch ?? 1;
      utterance.volume = options.volume ?? 1;
      utterance.onstart = started;
      utterance.onresume = started;
      utterance.onpause = () => current() && report("Paused");
      utterance.onend = () => finish("Completed");
      utterance.onerror = fail;
      report("Ready");
      window.speechSynthesis.speak(utterance);
    } else if ((options.cloud || (response.provider === "local-piper" &&
               ["hi", "hinglish"].includes(response.confirmed_language))) && response.fallback === false &&
               response.audio_url.length < 4000000 && response.audio_url.startsWith("data:audio/wav;base64,")) {
      // The site's media policy allows blob URLs. Never fetch a provider URL.
      const bytes = Uint8Array.from(atob(response.audio_url.split(",")[1]), c => c.charCodeAt(0));
      audioUrl = URL.createObjectURL(new Blob([bytes], { type: "audio/wav" }));
      audio = new Audio(audioUrl);
      audio.volume = options.volume ?? 1;
      audio.onplaying = started;
      audio.onpause = () => current() && report("Paused");
      audio.onended = () => finish("Completed");
      audio.onerror = fail;
      report("Ready");
      await audio.play();
    } else fail();
  } catch (error) {
    fail(error);
  }
}

export function usePlayback(scope = "") {
  const [state, setState] = useState<State>("Idle");
  const [reason, setReason] = useState("");
  useEffect(() => {
    window.addEventListener("sv-account-change", stopSpeech);
    window.addEventListener("pagehide", stopSpeech);
    window.addEventListener("storage", stopSpeech);
    return () => {
      window.removeEventListener("sv-account-change", stopSpeech);
      window.removeEventListener("pagehide", stopSpeech);
      window.removeEventListener("storage", stopSpeech);
      stopSpeech();
    };
  }, [scope]);
  const report: Report = (next, message) => { setState(next); setReason(message ?? ""); };
  return { state, report, status: reason ? state + " — " + reason : state,
    busy: ["Preparing", "Synthesizing", "Ready", "Playing", "Paused"].includes(state) };
}
