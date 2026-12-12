"use client";
import RequireAuth from "@/components/RequireAuth";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import DiffView from "@/components/DiffView";
import CandidatesPanel from "@/components/CandidatesPanel";
import Waveform from "@/components/Waveform";
import StageStepper from "@/components/StageStepper";
import Skeleton from "@/components/Skeleton";
import AudioPlayer from "@/components/AudioPlayer";
import { api, confirmedSpeechText, speakBrowser, stopBrowserSpeech, type ConfirmedSpeechResponse } from "@/lib/api";
import type { Candidate } from "@/lib/candidates";
import { resolveAudioUrl, tapToSpeak, type Card } from "@/lib/cards";
import { Recorder, toWav16kBlob, type MeterHandle } from "@/lib/audio";
import { stageForStatus, statusTone, isBusyStatus, formatElapsed } from "@/lib/stages";
import { CLIP_DATA, type ClipKey } from "@/lib/design-system";
import { asrLanguageHint, COMMUNICATION_LANGUAGES, languageLabel } from "@/lib/language";

type Suggestion = {
  suggestion_id: number; original_text: string; proposed_text: string; explanation: string;
  changed_words: { from: string; to: string; reason: string }[]; alternatives: string[];
  needs_clarification: boolean; clarification_question: string; abstained: boolean;
  meaning_risk: string; provider: string; model_version: string;
  candidates?: Candidate[];
};

type AsrInfo = {
  provider: string; model_version: string; fallback: boolean;
  uncertainty?: { kind: string; severity: string; message: string }[];
};

type ClarifyOption = { id: string; label: string; source: string };
type ClarifyQuestion = {
  id: string; target: string; question: string; options: ClarifyOption[];
  allows: string[]; severity?: string;
};

export default function Workspace() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const fresh = useSearchParams().get("fresh");
  const [transcript, setTranscript] = useState("");
  const [typed, setTyped] = useState("");
  const [lang, setLang] = useState("en");
  const [speechLang, setSpeechLang] = useState("en");
  const [outputScript, setOutputScript] = useState("mixed");
  const [allowCloudTranslation, setAllowCloudTranslation] = useState(false);
  const [translationNote, setTranslationNote] = useState("");
  const [transliterationPreview, setTransliterationPreview] = useState("");
  const [detectedLang, setDetectedLang] = useState<string | null>(null);
  const languageTouched = useRef(false);
  const [clip, setClip] = useState<ClipKey>("A");
  const [clipLang, setClipLang] = useState<"en" | "hi">("en");
  const [sug, setSug] = useState<Suggestion | null>(null);
  const [edit, setEdit] = useState("");
  const [status, setStatus] = useState("Listening");
  const [approvedId, setApprovedId] = useState<number | null>(null);
  const approvalVersion = useRef(0);
  const reconstructionAbort = useRef<AbortController | null>(null);
  const [reconstructing, setReconstructing] = useState(false);
  const [audioUrl, setAudioUrl] = useState("");
  const [recording, setRecording] = useState(false);
  const [pauseTolerance, setPauseTolerance] = useState(4);
  const [qualityAdvice, setQualityAdvice] = useState("");
  const [storeRecording, setStoreRecording] = useState(false);
  const [allowCloudAsr, setAllowCloudAsr] = useState(false);
  const [allowCloudReasoning, setAllowCloudReasoning] = useState(false);
  const [allowCloudTts, setAllowCloudTts] = useState(false);
  const [storedAudioIds, setStoredAudioIds] = useState<number[]>([]);
  const [accepted, setAccepted] = useState(false);
  const [toast, setToast] = useState("");
  const [rate, setRate] = useState(1.0);
  const [voices, setVoices] = useState<string[]>([]);
  const [voice, setVoice] = useState("");
  const [favs, setFavs] = useState<Card[]>([]);
  const [displayName, setDisplayName] = useState("");
  const [vocabCount, setVocabCount] = useState<number | null>(null);
  const [asr, setAsr] = useState<AsrInfo | null>(null);
  const [questions, setQuestions] = useState<ClarifyQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, unknown>>({});
  const [blockers, setBlockers] = useState<string[]>([]);
  const [replayUrl, setReplayUrl] = useState("");
  const [typedAnswer, setTypedAnswer] = useState<Record<string, string>>({});
  const editRef = useRef<HTMLTextAreaElement | null>(null);
  const audioEl = useRef<HTMLAudioElement | null>(null);
  const rec = useRef(new Recorder());
  const [elapsed, setElapsed] = useState(0);
  const [analyser, setAnalyser] = useState<AnalyserNode | null>(null);
  const meterRef = useRef<MeterHandle | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Derived presentation state — the status string stays the source of truth.
  const stage = stageForStatus(status);
  const tone = statusTone(status);
  const busy = isBusyStatus(status);

  function stopTimer() {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }

  // Never leave the mic meter or timer running after unmount.
  useEffect(() => () => {
    rec.current.cancel();
    reconstructionAbort.current?.abort();
    stopTimer();
    meterRef.current?.dispose();
    meterRef.current = null;
  }, []);

  function showToast(m: string) {
    setToast(m);
    setTimeout(() => setToast(""), 2800);
  }

  const runPipeline = useCallback(async (transcriptId: number, language: string) => {
    reconstructionAbort.current?.abort();
    const controller = new AbortController();
    reconstructionAbort.current = controller;
    const version = ++approvalVersion.current;
    setStatus("Understanding…");
    setReconstructing(true);
    setSug(null);
    setEdit("");
    setAccepted(false);
    setApprovedId(null);
    setQuestions([]);
    setTranslationNote("");
    setTransliterationPreview("");
    setAnswers({});
    setBlockers([]);
    setReplayUrl("");
    try {
      const s = (await api.reconstruct(transcriptId, "", allowCloudReasoning, controller.signal)) as Suggestion;
      if (version !== approvalVersion.current || controller.signal.aborted) return;
      setSug(s);
      setEdit(s.proposed_text);
      setDetectedLang(language);
      setStatus(s.abstained ? "The system is unsure — please check carefully." : "Review the suggestion. Nothing has been spoken.");
      if (s.needs_clarification) await loadQuestions(s.suggestion_id);
    } catch (e) {
      if (version === approvalVersion.current && !controller.signal.aborted)
        setStatus(`Could not reconstruct: ${e instanceof Error ? e.message : "unknown error"}. Your original words remain available; you can type or use the board.`);
    } finally {
      if (version === approvalVersion.current) {
        setReconstructing(false);
        reconstructionAbort.current = null;
        setAllowCloudReasoning(false);
      }
    }
  }, [allowCloudReasoning]);

  function cancelReconstruction() {
    approvalVersion.current += 1;
    reconstructionAbort.current?.abort();
    reconstructionAbort.current = null;
    setReconstructing(false);
    setSug(null);
    setApprovedId(null);
    setStatus("Stopped waiting for reconstruction. Your original words, typing and board remain available.");
  }

  async function loadQuestions(suggestionId: number) {
    try {
      const q = (await api.questions(suggestionId)) as {
        questions: ClarifyQuestion[]; answers: Record<string, unknown>;
        unresolved_blockers: string[]; audio_url: string;
      };
      setQuestions(q.questions || []);
      setAnswers(q.answers || {});
      setBlockers(q.unresolved_blockers || []);
      setReplayUrl(q.audio_url || "");
    } catch {
      setQuestions([]);
    }
  }

  async function answer(qid: string, kind: string, value?: string) {
    if (!sug) return;
    try {
      const r = (await api.answerQuestion(sug.suggestion_id, { question_id: qid, kind, value })) as {
        recorded: unknown; unresolved_blockers: string[];
      };
      setAnswers((prev) => ({ ...prev, [qid]: r.recorded }));
      setBlockers(r.unresolved_blockers || []);
      showToast("Answer recorded.");
    } catch (e) {
      showToast(e instanceof Error ? e.message : "Could not record answer.");
    }
  }

  useEffect(() => {
    // Warm up Chrome's async voice list so a matching voice exists by speak time.
    try { if (typeof window !== "undefined" && "speechSynthesis" in window) window.speechSynthesis.getVoices(); } catch { /* voice pick degrades honestly */ }
    (async () => {
      try {
        const me = (await api.me()) as { display_name?: string; email?: string };
        setDisplayName(me.display_name || me.email || "");
      } catch {}
      try {
        const prefs = (await api.prefs()) as { tts_speed?: number; preferred_language?: string; output_language?: string; script?: string };
        if (typeof prefs.tts_speed === "number") setRate(prefs.tts_speed);
        if (!languageTouched.current && ["auto", "en", "hi", "hinglish"].includes(prefs.preferred_language || ""))
          setLang(prefs.preferred_language!);
        if (["en", "hi", "hinglish"].includes(prefs.output_language || "")) setSpeechLang(prefs.output_language!);
        if (["native", "roman", "mixed"].includes(prefs.script || "")) setOutputScript(prefs.script!);
      } catch {}
      try {
        const v = (await api.vocab()) as unknown[];
        setVocabCount(Array.isArray(v) ? v.length : null);
      } catch {}
      try {
        setFavs(((await api.cards("", true)) as Card[]).slice(0, 4));
      } catch {}
      try {
        const detail = (await api.sessionDetail(Number(sessionId))) as { stored_audio?: { id: number }[] };
        setStoredAudioIds((detail.stored_audio || []).map((a) => a.id));
      } catch {}
    })();
  }, [sessionId]);

  useEffect(() => {
    (async () => {
      try {
        const v = (await api.voices(speechLang)) as { voices: (string | { id?: string; name?: string })[] };
        const names = (v.voices || []).map((x) => (typeof x === "string" ? x : x.name || x.id || "")).filter(Boolean);
        setVoices(names);
        setVoice((prev) => (prev && names.includes(prev) ? prev : names[0] || ""));
      } catch {}
    })();
  }, [speechLang]);

  useEffect(() => {
    const pending = sessionStorage.getItem("sv_pending_audio");
    if (pending && fresh) {
      sessionStorage.removeItem("sv_pending_audio");
      const { audioId, lang: l } = JSON.parse(pending);
      (async () => {
        try {
          const t = (await api.transcribe(audioId, asrLanguageHint(l))) as { transcript_id: number; text_original: string; language: string; reported_language?: string; provider: string; model_version: string; fallback: boolean; uncertainty: AsrInfo["uncertainty"] };
          setTranscript(t.text_original);
          setAsr({ provider: t.provider, model_version: t.model_version, fallback: t.fallback, uncertainty: t.uncertainty });
          await runPipeline(t.transcript_id, t.reported_language || t.language);
        } catch (e) {
          setStatus(e instanceof Error ? e.message : "Transcription failed. Type your sentence below instead.");
          setLang(l);
        }
      })();
    }
  }, [fresh, runPipeline]);

  function loadClip(k: ClipKey) {
    approvalVersion.current += 1;
    setClip(k);
    setAccepted(false);
    setApprovedId(null);
    const c = CLIP_DATA[k];
    const w = window as unknown as { _tid?: number; _audioId?: number };
    w._tid = undefined;
    w._audioId = undefined;
    setTranscript("");
    setEdit("");
    setSug(null);
    setTyped(c.verbatim);
    setStatus("Demo sample ready — press Understand to run it through the pipeline.");
    showToast(`Loaded demo sample ${k}`);
  }

  const clipClear = clipLang === "hi" ? CLIP_DATA[clip].clearHi : CLIP_DATA[clip].clearEn;
  const languageHint = asrLanguageHint(lang);

  function selectLanguage(next: "auto" | "en" | "hi" | "hinglish") {
    languageTouched.current = true;
    setLang(next);
    if (next !== "auto") setSpeechLang(next);
    void api.patchPrefs({ preferred_language: next, ...(next !== "auto" ? { output_language: next } : {}) }).catch(() =>
      showToast("Language selected for this session, but the preference could not be saved."));
  }

  async function record() {
    try {
      if (!recording) {
        setQualityAdvice("");
        setDetectedLang(null);
        await rec.current.start();
        meterRef.current = rec.current.attachMeter();
        setAnalyser(meterRef.current?.analyser ?? null);
        setElapsed(0);
        const t0 = Date.now();
        stopTimer();
        timerRef.current = setInterval(() => setElapsed((Date.now() - t0) / 1000), 500);
        setRecording(true);
        setStatus("Recording Active");
      } else {
        const blob = await rec.current.stop();
        const retainThisRecording = storeRecording;
        const cloudAsrForThisRecording = allowCloudAsr;
        setStoreRecording(false);
        setAllowCloudAsr(false);
        stopTimer();
        meterRef.current?.dispose();
        meterRef.current = null;
        setAnalyser(null);
        setRecording(false);
        let wav: Blob;
        try {
          setStatus("Preparing audio…");
          wav = await toWav16kBlob(blob);
        } catch {
          setStatus("This recording could not be read by your browser. Type your sentence below and press Understand.");
          return;
        }
        setStatus("Transcribing…");
        let audioId: number | null = null;
        if (retainThisRecording) {
          const up = (await api.uploadAudio(Number(sessionId), wav, true, pauseTolerance)) as { audio_id: number; audio_quality?: { advice?: string[] } };
          audioId = up.audio_id;
          setQualityAdvice(up.audio_quality?.advice?.[0] || "Recording received. You can continue with the available audio.");
          setStoredAudioIds((ids) => [...ids, up.audio_id]);
        }
        try {
          const t = (audioId === null
            ? await api.transcribeFile(Number(sessionId), wav, languageHint, cloudAsrForThisRecording, pauseTolerance)
            : await api.transcribe(audioId, languageHint, cloudAsrForThisRecording)) as {
              transcript_id: number; text_original: string; language: string; reported_language?: string;
              provider: string; model_version: string; fallback: boolean; uncertainty: AsrInfo["uncertainty"];
              audio_quality?: { advice?: string[] };
            };
          if (audioId === null) setQualityAdvice(t.audio_quality?.advice?.[0] || "Recording received. You can continue with the available audio.");
          (window as unknown as { _tid?: number })._tid = t.transcript_id;
          setTranscript(t.text_original);
          setAsr({ provider: t.provider, model_version: t.model_version,
            fallback: t.fallback, uncertainty: t.uncertainty });
          await runPipeline(t.transcript_id, t.reported_language || t.language);
        } catch (e) {
          setStatus(`Transcription failed: ${e instanceof Error ? e.message : "unknown error"}. ${audioId === null ? "Your recording was not kept." : "Your recording was kept with consent."} Type the sentence below and press Understand.`);
          (window as unknown as { _audioId?: number })._audioId = audioId ?? undefined;
        }
      }
    } catch (e) {
      const message = e instanceof Error && e.name === "NotAllowedError" ? "Microphone permission was denied. You can enable it in browser settings"
        : e instanceof Error && e.name === "NotFoundError" ? "No microphone was found"
          : e instanceof Error ? e.message : "Microphone unavailable";
      setStatus(`${message} — or type your sentence below.`);
    }
  }

  function cancelRecording() {
    rec.current.cancel();
    stopTimer();
    meterRef.current?.dispose();
    meterRef.current = null;
    setAnalyser(null);
    setRecording(false);
    setElapsed(0);
    setStatus("Recording cancelled. You can record again, type, or use the board.");
  }

  async function understandTyped() {
    if (!typed.trim()) return;
    setStatus("Understanding…");
    const audioId = (window as unknown as { _audioId?: number })._audioId;
    let transcriptId: number;
    if (audioId) {
      const t = (await api.transcribeManual(audioId, typed, lang)) as { transcript_id: number };
      transcriptId = t.transcript_id;
    } else {
      const t = (await api.transcribeManual(null, typed, lang, Number(sessionId))) as { transcript_id: number };
      transcriptId = t.transcript_id;
    }
    (window as unknown as { _tid?: number })._tid = transcriptId;
    setTranscript(typed);
    await runPipeline(transcriptId, lang);
  }

  async function revokeStoredAudio(audioId: number) {
    try {
      await api.revokeAudioStorage(Number(sessionId), audioId);
      setStoredAudioIds((ids) => ids.filter((id) => id !== audioId));
      setReplayUrl("");
      showToast("Recording storage revoked. Transcript remains available.");
    } catch (e) {
      setStatus(e instanceof Error ? e.message : "Could not revoke recording storage.");
    }
  }

  async function acceptBackend(kind: "accept" | "edit") {
    if (!sug) {
      showToast("Record or type a sentence first — there is nothing to confirm yet.");
      return;
    }
    if (blockers.length > 0) {
      showToast(`Answer the ${blockers.length} open clarification question${blockers.length > 1 ? "s" : ""} first — speech is blocked until then.`);
      return;
    }
    if (kind === "accept" && edit.trim() !== sug.proposed_text.trim()) {
      showToast("Your edit differs from the suggestion. Use Confirm my edit to approve the exact words shown.");
      editRef.current?.focus();
      return;
    }
    const version = ++approvalVersion.current;
    setApprovedId(null);
    try {
      const finalText = kind === "accept" ? sug.proposed_text : edit;
      const c = (await api.confirm({
        suggestion_id: sug.suggestion_id, final_text: finalText, language: speechLang,
        source: kind === "accept" ? "accepted" : "edited", save_as_learning: true,
      })) as { approved_message_id: number };
      if (version !== approvalVersion.current) return;
      setApprovedId(c.approved_message_id);
      setAccepted(true);
      setStatus("Confirmed. Only this text can now be spoken.");
      showToast("Message confirmed.");
    } catch (e) {
      showToast(e instanceof Error ? e.message : "Could not confirm.");
    }
  }

  async function reject() {
    approvalVersion.current += 1;
    setApprovedId(null);
    if (!sug) { setAccepted(false); showToast("Reverted to raw transcript."); return; }
    await api.feedback({ suggestion_id: sug.suggestion_id, final_text: transcript, kind: "reject" });
    setStatus("Rejected. Your original words are kept; nothing was spoken.");
    setSug(null);
    setAccepted(false);
  }

  async function translateForReview() {
    if (!sug || !edit.trim()) return;
    const version = ++approvalVersion.current;
    setApprovedId(null); setAccepted(false); setTranslationNote("");
    try {
      const result = await api.translate(edit, speechLang, allowCloudTranslation) as {
        original: string; translated: string; provider: string; translated_available: boolean;
        guard_warnings: string[];
      };
      setAllowCloudTranslation(false);
      if (version !== approvalVersion.current) return;
      if (!result.translated_available) {
        setTranslationNote("Translation is unavailable for this phrase. Your original words remain in the editor.");
        return;
      }
      setEdit(result.translated);
      setTranslationNote(`Translated suggestion from ${result.provider}. Review the exact text before confirming.${result.guard_warnings.length ? ` Warnings: ${result.guard_warnings.join("; ")}` : ""}`);
    } catch (e) {
      setTranslationNote(e instanceof Error ? e.message : "Translation failed. Your words remain unchanged.");
    }
  }

  async function showTransliteration() {
    if (!edit.trim() || outputScript === "mixed") return;
    const version = approvalVersion.current;
    try {
      const result = await api.transliterate(edit, outputScript as "native" | "roman") as {
        available: boolean; preview: string | null; note: string;
      };
      if (version !== approvalVersion.current) return;
      setTransliterationPreview(result.available && result.preview ? `Spelling preview: ${result.preview}. Review before using. ${result.note}` : result.note);
    } catch {
      setTransliterationPreview("Spelling preview unavailable. Your words remain unchanged.");
    }
  }

  async function speak() {
    if (!approvedId) {
      showToast("Confirm the message first — unconfirmed text is never spoken.");
      return;
    }
    const version = approvalVersion.current;
    try {
      const r = (await api.synthesize(approvedId, voice, rate, allowCloudTts)) as ConfirmedSpeechResponse;
      setAllowCloudTts(false);
      if (version !== approvalVersion.current) return;
      const confirmedText = confirmedSpeechText(r);
      const url = r.audio_url ? resolveAudioUrl(r.audio_url) : "";
      setAudioUrl(url);
      if (r.fallback) {
        const s = speakBrowser(confirmedText, r.confirmed_language);
        if (s.ok && s.voiceMatched === false)
          showToast(`No ${s.lang} voice installed on this device — install one, or set up Google TTS for real Hindi voices.`);
      } else requestAnimationFrame(() => audioEl.current?.play().catch(() => {}));
      setStatus("Speaking confirmed text.");
    } catch (e) {
      showToast(e instanceof Error ? e.message : "Could not synthesize.");
    }
  }

  function playSample() {
    speakBrowser(clipClear);
    setStatus("Playing a demo sample clip — this is not your message.");
  }

  async function savePhrase() {
    const text = (edit || sug?.proposed_text || "").trim();
    if (!text) {
      showToast("Nothing to save yet.");
      return;
    }
    try {
      await api.addVocabPhrase(text, lang);
      const v = (await api.vocab()) as unknown[];
      if (Array.isArray(v)) setVocabCount(v.length);
      showToast("Saved to your vocabulary.");
    } catch (e) {
      showToast(e instanceof Error ? e.message : "Could not save.");
    }
  }

  async function tapFav(card: Card) {
    try {
      stopBrowserSpeech();
      const r = await tapToSpeak(card, (url) => {
        setAudioUrl(url);
        requestAnimationFrame(() => audioEl.current?.play().catch(() => {}));
      });
      showToast(`Spoke (confirmed by tap): "${r.phrase}"`);
    } catch (e) {
      showToast(e instanceof Error ? e.message : "Could not speak this card.");
    }
  }

  return (
    <RequireAuth>
    <div className="flex flex-col w-full">
      <aside aria-label="Demo sample clips" className="w-full bg-surface-container-high px-margin py-space-sm flex flex-wrap items-center justify-between gap-space-md">
        <div className="flex items-center gap-space-sm min-w-0">
          <div className="flex flex-col min-w-0">
            <span className="font-label-sm text-label-sm text-primary uppercase font-bold tracking-wider">Samples (demo text, not your words)</span>
            <span className="font-body-sm text-body-sm text-on-surface truncate">Loading a sample fills the type box so you can run the real pipeline on it.</span>
          </div>
        </div>
        <div className="flex w-full min-w-0 max-w-full items-center gap-space-xs overflow-x-auto py-1 lg:w-auto" role="group" aria-label="Sample clips">
          <span className="font-label-sm text-label-sm text-on-surface-variant hidden lg:inline mr-space-xs">Load sample:</span>
          {(Object.keys(CLIP_DATA) as ClipKey[]).map((k) => (
            <button key={k} onClick={() => loadClip(k)} className={`min-h-[44px] px-space-md py-space-xs rounded-full text-label-sm font-label-sm ${clip === k ? "bg-surface text-on-surface" : "bg-surface-container text-on-surface-variant hover:text-on-surface"}`}>
              <span>{CLIP_DATA[k].label}</span>
            </button>
          ))}
          <button onClick={playSample} className="min-h-[44px] px-space-md py-space-xs rounded-full text-label-sm font-label-sm bg-surface-container">Play sample aloud</button>
          <span className="font-label-sm text-label-sm text-on-surface-variant hidden lg:inline">Sample text:</span>
          {(["en", "hi"] as const).map((l) => (
            <button key={l} onClick={() => setClipLang(l)} aria-pressed={clipLang === l} className={`min-h-[44px] px-3 rounded-full text-label-sm font-label-sm ${clipLang === l ? "bg-primary text-on-primary" : "bg-surface-container"}`}>{l === "en" ? "EN" : "हिं"}</button>
          ))}
        </div>
      </aside>

      <div className="w-full px-margin py-space-lg grid grid-cols-1 lg:grid-cols-12 gap-gutter items-start max-w-7xl mx-auto">
        <nav aria-label="Workspace navigation" className="lg:col-span-3 flex flex-col gap-space-md">
          <div className="bg-surface-container rounded-xl p-space-md flex flex-col gap-space-xs">
            <span className="font-label-sm text-label-sm uppercase tracking-wider text-on-surface-variant px-space-sm mb-space-xs font-semibold">Go to</span>
            {[
              [`/communicate/${sessionId}`, "Workspace"],
              ["/board", "Communication board"],
              ["/vocabulary", "Vocabulary"],
              ["/learn", "Learning"],
              ["/history", "History"],
              ["/settings", "Settings"],
            ].map(([href, label]) => (
              <Link key={href as string} href={href as string} className="px-space-md py-space-md rounded-lg font-label-lg text-label-lg text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface min-h-[52px] flex items-center">
                <span className="truncate">{label}</span>
              </Link>
            ))}
          </div>
          <section aria-labelledby="how-heading" className="bg-surface-container-low rounded-xl p-space-md flex flex-col gap-space-sm">
            <h2 className="font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider font-semibold" id="how-heading">How this works</h2>
            <p className="font-body-sm text-body-sm text-on-surface-variant">Record or type, review the suggestion against your original words, confirm, then speak. Unconfirmed text is never spoken.</p>
          </section>
          <section aria-label="Your account" className="bg-surface-container-low rounded-xl p-space-md flex items-center gap-space-md">
            <div className="w-10 h-10 rounded-full bg-secondary-container text-on-secondary-container flex items-center justify-center font-bold" aria-hidden>{(displayName || "?")[0]?.toUpperCase()}</div>
            <div className="flex flex-col min-w-0"><span className="font-label-lg text-label-lg text-on-surface font-bold truncate">{displayName || "…"}</span><span className="font-body-sm text-body-sm text-on-surface-variant truncate">{vocabCount === null ? "vocabulary…" : `${vocabCount} saved words`}</span></div>
          </section>
        </nav>

        <div className="lg:col-span-9 flex flex-col gap-space-lg">
          <section aria-labelledby="stage-heading" className="bg-surface-container rounded-xl p-space-lg flex flex-col gap-space-lg">
            <div className="flex flex-wrap items-center justify-between gap-space-md">
              <div className="flex items-center gap-space-md">
                <span className="inline-flex p-2 rounded-lg bg-surface-container-high text-primary"><span className="material-symbols-outlined text-[24px]">mic</span></span>
                <div><h1 className="font-headline-md text-headline-md font-bold text-on-surface" id="stage-heading">Say it your way</h1><p className="font-body-sm text-body-sm text-on-surface-variant">Record, or type if recording is hard today</p></div>
              </div>
              <div className="flex items-center gap-space-xs bg-surface-container-lowest px-space-md py-space-sm rounded-full">
                <span aria-hidden className={`w-2.5 h-2.5 rounded-full ${tone === "recording" ? "bg-error animate-pulse" : tone === "busy" ? "bg-tertiary animate-pulse" : tone === "error" ? "bg-error" : "bg-primary"}`} />
                <span className={`font-label-md text-label-md font-bold uppercase tracking-wider ${tone === "recording" || tone === "error" ? "text-error" : "text-primary"}`} role="status">{status}</span>
              </div>
            </div>
            {reconstructing && <button type="button" onClick={cancelReconstruction} className="min-h-[48px] px-4 rounded-xl bg-surface-container-high text-on-surface font-semibold self-start">Cancel reconstruction</button>}
            <div className="flex flex-col lg:flex-row items-center gap-space-lg bg-surface-container-lowest p-space-lg rounded-xl">
              <div className="flex flex-col items-center gap-space-sm">
                <div className="relative">
                  {recording && <span className="rec-ring" aria-hidden />}
                  <button aria-label={recording ? "Stop recording" : "Start recording"} onClick={record} type="button" className="relative w-28 h-28 rounded-full bg-primary text-on-primary flex flex-col items-center justify-center pressable">
                    <span className="material-symbols-outlined text-[44px]" aria-hidden>mic</span><span className="font-label-sm text-label-sm font-bold mt-1">{recording ? "STOP" : "HOLD / TAP"}</span>
                  </button>
                </div>
                {recording && <button type="button" onClick={cancelRecording} className="min-h-[48px] px-4 rounded-xl bg-surface-container-high text-on-surface font-semibold">Cancel recording</button>}
                <span className="font-label-sm text-label-sm text-on-surface-variant">{recording ? `Recording ${formatElapsed(elapsed)} — tap STOP when done` : "Dwell or Spacebar"}</span>
              </div>
              <div className="w-full flex-1 flex flex-col gap-space-xs">
                <div className="flex items-center justify-between font-label-sm text-label-sm text-on-surface-variant px-space-xs">
                  <span>{recording ? "Recording — live level" : "Sound level (display only)"}</span>
                  <span className="tabular-nums font-bold text-on-surface" aria-label={`Elapsed recording time ${formatElapsed(elapsed)}`}>{formatElapsed(elapsed)}</span>
                </div>
                <div className="flex flex-wrap items-center gap-2 px-space-xs" role="group" aria-label="Language you will speak">
                  <span className="font-label-sm text-label-sm text-on-surface-variant">I speak:</span>
                  {COMMUNICATION_LANGUAGES.map(({ id, label }) => (
                    <button key={id} type="button" onClick={() => selectLanguage(id)} disabled={recording || reconstructing} aria-pressed={lang === id} className={`min-h-[48px] px-4 rounded-full font-semibold text-label-sm font-label-sm disabled:opacity-50 ${lang === id ? "bg-primary text-on-primary" : "bg-surface-container-high text-on-surface-variant"}`}>{label}</button>
                  ))}
                </div>
                <details className="text-sm text-on-surface-variant">
                  <summary className="min-h-[44px] cursor-pointer py-2">Writing and speech preferences</summary>
                  <div className="flex flex-wrap gap-3 py-2">
                    <label>Speech language
                      <select aria-label="Language for confirmed speech" value={speechLang} onChange={(e) => {
                        setSpeechLang(e.target.value); setVoice("");
                        void api.patchPrefs({ output_language: e.target.value }).catch(() => showToast("Speech language selected for this session; saving failed."));
                      }} className="ml-2 min-h-[48px] rounded-lg bg-surface-container-high px-3">
                        {COMMUNICATION_LANGUAGES.filter((item) => item.id !== "auto").map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
                      </select>
                    </label>
                    <label>Preferred writing script
                      <select aria-label="Preferred writing script" value={outputScript} onChange={(e) => {
                        setOutputScript(e.target.value);
                        void api.patchPrefs({ script: e.target.value }).catch(() => showToast("Writing preference selected for this session; saving failed."));
                      }} className="ml-2 min-h-[48px] rounded-lg bg-surface-container-high px-3">
                        <option value="mixed">Keep mixed scripts</option><option value="native">Devanagari preferred</option><option value="roman">Roman preferred</option>
                      </select>
                    </label>
                  </div>
                  <p>Writing preference is advisory. Review and edit the exact text before confirming speech.</p>
                </details>
                <Waveform analyser={analyser} active={recording} label={recording ? "Live microphone level" : "Sound level display"} />
                <label className="flex items-center gap-2 text-sm text-on-surface-variant">Pause tolerance for activity notes
                  <select value={pauseTolerance} onChange={(event) => setPauseTolerance(Number(event.target.value))} className="min-h-[48px] rounded-lg bg-surface-container-high px-3 text-on-surface">
                    <option value={2}>2 seconds</option><option value={4}>4 seconds</option><option value={8}>8 seconds</option>
                  </select>
                </label>
                <p className="text-sm text-on-surface-variant">Recording ends only when you choose Stop. Quiet speech and pauses stay in the recording.</p>
                {recording && elapsed >= 50 && <p role="status" className="text-sm text-on-surface-variant">This service accepts up to 60 seconds per recording. You can finish this message, then start another recording or type more.</p>}
                {qualityAdvice && <p role="status" className="text-sm text-on-surface-variant">{qualityAdvice}</p>}
                <div className="flex flex-col gap-2 text-sm text-on-surface-variant">
                  <label className="flex items-start gap-2"><input type="checkbox" checked={storeRecording} onChange={(e) => setStoreRecording(e.target.checked)} />
                    <span>Keep my next recording for replay and history (up to 30 days). I can revoke this later.</span></label>
                  <label className="flex items-start gap-2"><input type="checkbox" checked={allowCloudAsr} onChange={(e) => setAllowCloudAsr(e.target.checked)} />
                    <span>Allow this recording to be sent to the configured cloud speech provider for transcription. If unchecked, local recognition may run when configured; I can also type or use the board.</span></label>
                  <label className="flex items-start gap-2"><input type="checkbox" checked={allowCloudReasoning} onChange={(e) => setAllowCloudReasoning(e.target.checked)} />
                    <span>Allow my transcript and approved context to be sent to the configured cloud reconstruction provider for this message.</span></label>
                  {!storeRecording && <p>Recording bytes are processed for this request only and are not kept for replay.</p>}
                  {storedAudioIds.map((id) => <button key={id} type="button" onClick={() => revokeStoredAudio(id)}
                    className="self-start min-h-[44px] px-3 rounded-lg bg-surface-container-high text-on-surface">
                    Revoke storage for recording {id}
                  </button>)}
                </div>
                <div className="flex min-w-0 flex-col gap-space-sm sm:flex-row sm:items-center sm:justify-between">
                  <span className="text-on-surface-variant font-label-sm text-label-sm">Speech recognition is imperfect. Recording bytes are kept only with permission.</span>
                  <div className="flex min-w-0 gap-2">
                    <input aria-label="Type your sentence" className="min-w-0 flex-1 text-sm bg-surface-container border border-surface-container-high rounded-lg px-3 py-2 text-on-surface" placeholder="Or type…" value={typed} onChange={(e) => setTyped(e.target.value)} />
                    <button onClick={understandTyped} className="h-10 shrink-0 px-space-md rounded-lg bg-surface-container-high text-on-surface font-label-md text-label-md">Understand</button>
                  </div>
                </div>
              </div>
            </div>
          </section>

          <div className="bg-surface-container rounded-xl px-space-lg py-space-md">
            <StageStepper stage={stage} />
          </div>

          <section aria-label="Speech Reconstruction Comparison" className="grid grid-cols-1 md:grid-cols-2 gap-gutter items-stretch">
            <article className="bg-surface-container rounded-xl p-space-lg flex flex-col gap-space-sm">
              <div className="flex items-center gap-space-xs"><span className="material-symbols-outlined text-on-surface-variant text-[20px]">hearing</span><h2 className="font-label-lg text-label-lg font-bold text-on-surface">What We Heard</h2></div>
              <p className="font-body-sm text-body-sm text-on-surface-variant">Original transcript or typed text. Never overwritten by a suggestion.</p>
              <div className="bg-surface-container-lowest p-space-md rounded-lg min-h-[140px] font-body-xl text-body-xl text-on-surface">
                {transcript ? (
                  <span key={transcript} className="fade-in block">{transcript}</span>
                ) : busy ? (
                  <Skeleton height={140} label="Transcribing your audio" />
                ) : (
                  "No audio recorded yet. Tap microphone or load sample clip above."
                )}
              </div>
              {asr && (
                <div className="flex flex-col gap-1" aria-label="Recognition evidence">
                  <p className="font-body-sm text-body-sm text-on-surface-variant">
                    Heard by {asr.provider}{asr.model_version ? ` (${asr.model_version})` : ""}{asr.fallback ? " (typed fallback — no speech recognition ran)" : ""}. No calibrated correctness score is claimed.
                  </p>
                  {(asr.uncertainty || []).filter((u) => u.severity !== "info").slice(0, 2).map((u, i) => (
                    <p key={i} className="inline-flex items-center gap-1 font-body-sm text-body-sm text-on-surface bg-surface-container-high rounded-lg px-2 py-1 self-start">
                      <span className="material-symbols-outlined text-[16px]" aria-hidden>warning</span>{u.message}
                    </p>
                  ))}
                </div>
              )}
              {sug && <div className="mt-1"><DiffView original={sug.original_text} proposed={sug.proposed_text} /></div>}
            </article>
            <article className="bg-surface-container-high rounded-xl p-space-lg flex flex-col gap-space-sm">
              <div className="flex items-center justify-between"><h2 className="font-label-lg text-label-lg font-bold text-primary">Suggested clearer message</h2>{sug && <span className="font-label-sm text-label-sm bg-primary/10 text-primary px-2.5 py-1 rounded-md font-bold">{sug.abstained ? "Unsure — check me" : `${sug.provider} · ${sug.meaning_risk} risk`}</span>}</div>
              <div className="flex items-center gap-space-xs bg-surface-container px-3 py-1 rounded-lg self-start" aria-label="Detected language">
                <span className="font-label-sm text-label-sm text-on-surface-variant">{asr ? "ASR reported language" : "Selected message language"}: <strong className="text-on-surface">{languageLabel(detectedLang || lang)}</strong>{detectedLang && detectedLang !== lang ? <span> (selected: {languageLabel(lang)})</span> : null}</span>
              </div>
              {detectedLang && detectedLang !== lang && <p className="text-sm text-on-surface-variant">If recognition chose the wrong language, select the right language above and review the exact words before confirmation.</p>}
              <div className="bg-surface-container-lowest p-space-md rounded-lg min-h-[140px] font-body-xl text-body-xl text-on-surface">
                {sug ? (
                  <span key={sug.suggestion_id} className="fade-in block">{edit || sug.proposed_text}</span>
                ) : busy ? (
                  <Skeleton height={140} label="Understanding your message" />
                ) : (
                  "Record, type, or load a sample above to get a suggestion here."
                )}
              </div>
              {sug && <p className="font-body-sm text-body-sm text-on-surface-variant"><strong className="text-on-surface">Why this change:</strong> {sug.explanation}</p>}
              {sug && sug.candidates?.some((c) => c.guards?.length) && (
                <p className="font-body-sm text-body-sm text-on-surface-variant" role="status">
                  Some alternative readings may change important words. Review their warnings and your original transcript before confirming.
                </p>
              )}
              {sug && (
                <label className="block"> <span className="text-sm font-semibold">Edit before confirming</span>
                  <textarea ref={editRef} aria-label="Edit suggestion" rows={2} className="mt-1 w-full text-base bg-surface-container-lowest border border-surface-container-high rounded-lg px-3 py-2 text-on-surface" value={edit} onChange={(e) => { approvalVersion.current += 1; setEdit(e.target.value); setApprovedId(null); setAccepted(false); }} />
                </label>
              )}
              {sug && <div className="flex flex-col gap-2 text-sm">
                {outputScript !== "mixed" && <button type="button" onClick={() => void showTransliteration()} className="min-h-[48px] px-4 rounded-xl bg-surface-container font-semibold self-start">Show {outputScript === "roman" ? "Roman" : "Devanagari"} spelling preview</button>}
                {transliterationPreview && <p role="status">{transliterationPreview}</p>}
                <button type="button" onClick={() => void translateForReview()} disabled={reconstructing} className="min-h-[48px] px-4 rounded-xl bg-surface-container font-semibold self-start">Translate editor to {languageLabel(speechLang)} for review</button>
                <label className="flex items-start gap-2"><input type="checkbox" checked={allowCloudTranslation} onChange={(e) => setAllowCloudTranslation(e.target.checked)} />Allow this text to be sent to the configured cloud translation provider for this request</label>
                {translationNote && <p role="status">{translationNote}</p>}
              </div>}
            </article>
          </section>

          {sug && sug.candidates && (
            <CandidatesPanel
              candidates={sug.candidates}
              onUse={(t) => { approvalVersion.current += 1; setEdit(t); setApprovedId(null); setAccepted(false); setTimeout(() => editRef.current?.focus(), 0); }}
            />
          )}

          {sug && sug.needs_clarification && (
            <section aria-labelledby="clarify-heading" className="bg-surface-container rounded-xl p-space-lg flex flex-col gap-space-md">
              <div>
                <h2 className="font-headline-sm text-headline-sm font-bold text-on-surface" id="clarify-heading">A quick check before you confirm</h2>
                <p className="font-body-sm text-body-sm text-on-surface-variant">The system is unsure about {blockers.length > 0 ? `${blockers.length} thing${blockers.length > 1 ? "s" : ""} that could change meaning` : "something"} — speech stays locked until blockers are answered or skipped. Your original audio is below for replay.</p>
              </div>
              {replayUrl && <AudioPlayer src={resolveAudioUrl(replayUrl)} label="Replay your original recording" kind="original" />}
              {questions.map((q) => (
                <div key={q.id} className="bg-surface-container-lowest rounded-lg p-space-md flex flex-col gap-2">
                  <p className="font-label-lg text-label-lg font-semibold text-on-surface">{q.question}</p>
                  {answers[q.id] !== undefined && <p className="font-body-sm text-body-sm text-primary">Answered — thank you.</p>}
                  {answers[q.id] === undefined && (
                    <>
                      <div className="flex flex-wrap gap-2">
                        {q.options.map((o) => (
                          <button key={o.id} onClick={() => answer(q.id, "select", o.id)} className="min-h-[52px] px-4 rounded-xl bg-surface-container-high font-semibold" title={o.source}>{o.label}</button>
                        ))}
                      </div>
                      <div className="flex flex-col sm:flex-row gap-2">
                        <input aria-label={`Type your answer for: ${q.question}`} className="flex-1 rounded-lg px-3 py-2 min-h-[52px] bg-surface-container border border-surface-container-high" placeholder="Or type the right word…" value={typedAnswer[q.id] || ""} onChange={(e) => setTypedAnswer((p) => ({ ...p, [q.id]: e.target.value }))} />
                        <button onClick={() => answer(q.id, "type", typedAnswer[q.id])} className="min-h-[52px] px-4 rounded-xl bg-surface-container-high font-semibold">Send</button>
                        <button onClick={() => answer(q.id, "skip")} className="min-h-[52px] px-4 rounded-xl font-semibold opacity-70">Skip (keep uncertain)</button>
                      </div>
                    </>
                  )}
                </div>
              ))}
              {blockers.length === 0 && questions.length > 0 && (
                <button onClick={() => { const tid = (window as unknown as { _tid?: number })._tid; if (tid) runPipeline(tid, lang); }} className="min-h-[56px] px-space-lg rounded-xl bg-primary text-on-primary font-bold self-start">Re-check with my answers</button>
              )}
            </section>
          )}

          <section aria-label="Confirmation" className="bg-surface-container rounded-xl p-space-md flex flex-wrap items-center gap-space-md">
            <div className="flex flex-wrap items-center gap-space-sm flex-1">
              <button onClick={() => acceptBackend("accept")} disabled={!sug} className="pressable min-h-[56px] px-space-lg rounded-xl bg-primary text-on-primary font-label-lg text-label-lg font-bold disabled:opacity-40 flex items-center gap-2"><span className="material-symbols-outlined" aria-hidden>check_circle</span>Accept suggestion</button>
              <button onClick={() => acceptBackend("edit")} disabled={!sug} className="pressable min-h-[56px] px-space-lg rounded-xl bg-surface-container-high text-on-surface font-label-lg text-label-lg disabled:opacity-40 flex items-center gap-2"><span className="material-symbols-outlined" aria-hidden>edit_note</span>Confirm my edit</button>
              <button onClick={() => editRef.current?.focus()} className="pressable min-h-[56px] px-space-lg rounded-xl bg-surface-container-high text-on-surface font-label-lg text-label-lg flex items-center gap-2"><span className="material-symbols-outlined" aria-hidden>edit</span>Edit first</button>
              <button onClick={reject} className="pressable min-h-[56px] px-space-md rounded-xl bg-surface-container-high text-on-surface-variant font-label-lg text-label-lg flex items-center gap-2"><span className="material-symbols-outlined" aria-hidden>replay</span>Keep original</button>
              <button onClick={savePhrase} className="pressable min-h-[56px] px-space-md rounded-xl bg-surface-container-high text-on-surface-variant font-label-lg text-label-lg flex items-center gap-2"><span className="material-symbols-outlined" aria-hidden>bookmark_add</span>Save to vocabulary</button>
            </div>
            <span className="text-on-surface-variant font-label-sm text-label-sm">{approvedId ? <span className="text-primary font-bold">Confirmed — only this text can be spoken</span> : "Awaiting your confirmation"}</span>
          </section>

          <section aria-labelledby="tts-heading" className="bg-surface-container-high rounded-xl p-space-lg flex flex-col gap-space-md">
            <div className="flex flex-wrap items-center justify-between gap-space-md">
              <div><h2 className="font-headline-sm text-headline-sm font-bold text-on-surface" id="tts-heading">Speak confirmed text</h2><p className="font-body-sm text-body-sm text-on-surface-variant">Only the text you confirmed above can be spoken. The button stays locked until then.</p></div>
              {voices.length > 0 && (
                <div className="flex items-center gap-space-xs bg-surface-container px-space-sm py-1.5 rounded-lg">
                  <label htmlFor="voiceSelect" className="font-label-sm text-label-sm text-on-surface-variant">Voice</label>
                  <select id="voiceSelect" value={voice} onChange={(e) => setVoice(e.target.value)} className="bg-transparent text-on-surface font-label-sm text-label-sm cursor-pointer min-h-[48px]">
                    {voices.map((v) => (
                      <option key={v} className="bg-surface-container" value={v}>{v}</option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        const p = await api.previewVoice(speechLang, voice, rate);
                        setAudioUrl((prev) => { if (prev.startsWith("blob:")) URL.revokeObjectURL(prev); return p.blobUrl; });
                        showToast(`Preview: fixed sample in ${p.provider === "google" ? "selected voice" : "browser fallback tone"}.`);
                      } catch (e) { showToast(e instanceof Error ? e.message : "Preview failed."); }
                    }}
                    className="min-h-[48px] px-3 rounded-lg bg-surface-container-high text-on-surface font-semibold"
                    aria-label="Preview selected voice with a fixed sample"
                  >
                    Preview
                  </button>
                </div>
              )}
            </div>
            <div className="bg-surface-container p-space-md rounded-lg">
              <label className="flex flex-col gap-1 font-label-sm text-label-sm text-on-surface-variant">Speaking speed <span className="text-primary font-bold">{rate.toFixed(2)}x</span><input type="range" min={0.5} max={1.5} step={0.05} value={rate} onChange={(e) => setRate(Number(e.target.value))} className="w-full accent-primary" aria-label="Speaking speed" /></label>
            </div>
            <label className="flex items-start gap-2 text-sm text-on-surface-variant"><input type="checkbox" checked={allowCloudTts} onChange={(e) => setAllowCloudTts(e.target.checked)} />
              <span>Allow this confirmed message to be sent to the configured cloud speech provider. Without permission, device speech is available when no cloud provider is configured.</span></label>
            <div className="flex flex-col sm:flex-row items-center gap-space-md">
              <button onClick={speak} disabled={!approvedId} className={`pressable w-full flex-1 min-h-[64px] px-space-xl rounded-xl font-label-lg text-label-lg font-bold flex items-center justify-center gap-3 ${approvedId ? "bg-primary text-on-primary" : "bg-surface-container-highest cursor-not-allowed"}`}>
                <span className="material-symbols-outlined text-[28px]" aria-hidden>volume_up</span>{approvedId ? "Speak confirmed text" : "Speak (locked until confirmed)"}
              </button>
              {audioUrl && <AudioPlayer src={audioUrl} label="Confirmed speech playback" kind="confirmed" audioRef={audioEl} />}
              <button onClick={() => { approvalVersion.current += 1; stopBrowserSpeech(); audioEl.current?.pause(); setAudioUrl(""); }} className="min-h-[64px] px-space-md rounded-xl bg-surface-container text-on-surface font-label-md text-label-md">Stop</button>
            </div>
          </section>

          <section aria-labelledby="quickboard-heading" className="bg-surface-container rounded-xl p-space-lg flex flex-col gap-space-md">
            <div className="flex items-center justify-between gap-space-xs">
              <h2 className="font-headline-sm text-headline-sm font-bold text-on-surface" id="quickboard-heading">Your favorite cards</h2>
              <Link href="/board" className="font-label-md text-label-md text-primary font-semibold min-h-[48px] flex items-center">Open full board</Link>
            </div>
            {favs.length === 0 && <p className="font-body-sm text-body-sm text-on-surface-variant">No favorites yet — star cards on the <Link href="/board" className="text-primary font-semibold">board</Link> and they appear here. Tapping one speaks it immediately (a tap is your confirmation).</p>}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-space-sm">
              {favs.map((c) => (
                <button key={c.id} onClick={() => tapFav(c)} type="button" className="min-h-[58px] p-space-md rounded-xl bg-surface-container-high text-on-surface font-label-lg text-label-lg text-left" aria-label={`Speak: ${c.label}`}>
                  <span className="truncate">{c.emoji ? `${c.emoji} ` : ""}{c.label}</span>
                </button>
              ))}
            </div>
          </section>
        </div>
      </div>
      {toast && <div role="status" className="toast-in fixed bottom-6 right-6 z-50 bg-primary text-on-primary px-space-lg py-space-md rounded-xl font-label-lg text-label-lg font-bold flex items-center gap-space-sm"><span className="material-symbols-outlined text-[22px]" aria-hidden>check_circle</span>{toast}</div>}
    </div>
    </RequireAuth>
  );
}
