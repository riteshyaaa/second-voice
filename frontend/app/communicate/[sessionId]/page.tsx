"use client";
import RequireAuth from "@/components/RequireAuth";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import DiffView from "@/components/DiffView";
import CandidatesPanel from "@/components/CandidatesPanel";
import Waveform from "@/components/Waveform";
import StageStepper from "@/components/StageStepper";
import { useLayoutChoices } from "@/lib/display";
import AudioPlayer from "@/components/AudioPlayer";
import { localVoices, playSpeech, pauseSpeech, resumeSpeech, stopSpeech, usePlayback } from "@/lib/playback";
import { api, type ConfirmedSpeechResponse } from "@/lib/api";
import type { Candidate } from "@/lib/candidates";
import { tapToSpeak, type Card } from "@/lib/cards";
import { Recorder, toWav16kBlob, type MeterHandle } from "@/lib/audio";
import { LiveRecorder, type StreamStatus } from "@/lib/streaming";
import { formatElapsed } from "@/lib/stages";
import { CLIP_DATA, type ClipKey } from "@/lib/design-system";
import { asrLanguageHint, COMMUNICATION_LANGUAGES, languageLabel } from "@/lib/language";

type Suggestion = {
  suggestion_id: number;
  original_text: string;
  proposed_text: string;
  explanation: string;
  changed_words: { from: string; to: string; reason: string }[];
  alternatives: string[];
  needs_clarification: boolean;
  clarification_question: string;
  abstained: boolean;
  meaning_risk: string;
  provider: string;
  model_version: string;
  candidates?: Candidate[];
};

type AsrInfo = {
  provider: string;
  model_version: string;
  fallback: boolean;
  uncertainty?: { kind: string; severity: string; message: string }[];
};

type ClarifyOption = { id: string; label: string; source: string };
type ClarifyQuestion = {
  id: string;
  target: string;
  question: string;
  options: ClarifyOption[];
  allows: string[];
  severity?: string;
};

function OriginalAudio({ path }: { path: string }) {
  const [requested, request] = useState(false);
  const [src, setSrc] = useState("");
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    if (!requested) return;
    const controller = new AbortController();
    let url = "";
    api
      .originalAudio(path, controller.signal)
      .then((blob) => {
        if (!controller.signal.aborted) {
          url = URL.createObjectURL(blob);
          setSrc(url);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true);
      });
    return () => {
      controller.abort();
      if (url) URL.revokeObjectURL(url);
    };
  }, [path, requested]);
  if (failed) return <p role="alert">Recording unavailable. Check storage permission or review the transcript.</p>;
  if (src) return <AudioPlayer src={src} label="Replay your original recording" kind="original" />;
  return (
    <button onClick={() => request(!requested)}>
      {requested ? "Cancel loading audio" : "Load original recording"}
    </button>
  );
}

export default function Workspace() {
  const { sessionId } = useParams<{ sessionId: string }>();
  return (
    <RequireAuth>
      <Session key={sessionId} />
    </RequireAuth>
  );
}

function Session() {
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
  const [status, setStatus] = useState("Ready. Choose recording, typing or a board phrase.");
  const [confirmedLanguage, setConfirmedLanguage] = useState("");
  const [approvedId, setApprovedId] = useState<number | null>(null);
  const approvalVersion = useRef(0);
  const reconstructionAbort = useRef<AbortController | null>(null);
  const [reconstructing, setReconstructing] = useState(false);
  const playback = usePlayback(String(sessionId));
  const [provider, setProvider] = useState<"device" | "configured">("device");
  const [cloud, setCloud] = useState("");
  const [pitch, setPitch] = useState(1);
  const [volume, setVolume] = useState(1);
  const [recording, setRecording] = useState(false);
  const [liveState, setLiveState] = useState<StreamStatus | "IDLE">("IDLE");
  const [provisional, setProvisional] = useState("");
  const [liveConnection, setLiveConnection] = useState("Disconnected");
  const live = useRef<LiveRecorder | null>(null);
  const [pauseTolerance, setPauseTolerance] = useState(4);
  const [qualityAdvice, setQualityAdvice] = useState("");
  const [storeRecording, setStoreRecording] = useState(false);
  const [allowCloudAsr, setAllowCloudAsr] = useState(false);
  const [allowCloudReasoning, setAllowCloudReasoning] = useState(false);
  const [allowCloudTts, setAllowCloudTts] = useState(false);
  const [storedAudioIds, setStoredAudioIds] = useState<number[]>([]);

  const [toast, setToast] = useState("");
  const [rate, setRate] = useState(1.0);
  const [voices, setVoices] = useState<string[]>([]);
  const [voice, setVoice] = useState("");
  const [favs, setFavs] = useState<Card[]>([]);
  const [favoritesError, setFavoritesError] = useState(false);
  const [displayName, setDisplayName] = useState("");
  const [vocabCount, setVocabCount] = useState<number | null>(null);
  const [asr, setAsr] = useState<AsrInfo | null>(null);
  const [questions, setQuestions] = useState<ClarifyQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, unknown>>({});
  const [blockers, setBlockers] = useState<string[]>([]);
  const [replayUrl, setReplayUrl] = useState("");
  const [typedAnswer, setTypedAnswer] = useState<Record<string, string>>({});
  const editRef = useRef<HTMLTextAreaElement | null>(null);

  const rec = useRef(new Recorder());
  const [elapsed, setElapsed] = useState(0);
  const [analyser, setAnalyser] = useState<AnalyserNode | null>(null);
  const meterRef = useRef<MeterHandle | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const { layout, choose, warning } = useLayoutChoices();
  const simple = layout.simple === "true";
  const [pending, setPending] = useState("");
  const [paused, setPaused] = useState(false);
  const [showWritten, setShowWritten] = useState(false);
  const [offline, setOffline] = useState(false);
  const [needsReview, setNeedsReview] = useState(false);
  const [questionError, setQuestionError] = useState(false);
  const work = useRef<AbortController | null>(null);
  const transcriptId = useRef<number>();
  const pendingControls = useRef<HTMLDivElement>(null);
  const captureControls = useRef<HTMLDivElement>(null);
  const stopButton = useRef<HTMLButtonElement>(null);
  const voiceTouched = useRef(false);

  const review = useRef<HTMLElement>(null);
  const speech = useRef<HTMLElement>(null);
  const liveActive = ["CONNECTING", "RECORDING", "PAUSED", "FINALIZING"].includes(liveState);
  const processing = !!pending || reconstructing;
  const locked = processing || liveActive || recording;
  const messageLang = lang === "hi" ? (outputScript === "roman" ? "hi-Latn" : "hi") : lang === "en" ? "en" : undefined;

  useEffect(() => {
    if (document.activeElement !== document.body) return;
    if (processing && pending !== "Microphone permission") pendingControls.current?.querySelector("button")?.focus();
    else if (playback.busy && approvedId) stopButton.current?.focus();
    else if (recording || liveActive || pending === "Microphone permission")
      captureControls.current?.querySelector("button")?.focus();
  }, [recording, liveActive, liveState, pending, playback.busy, approvedId, processing]);

  function resetApproval() {
    stopSpeech();
    approvalVersion.current++;
    setApprovedId(null);

    setAllowCloudTranslation(false);
    setAllowCloudTts(false);
    setTranslationNote("");
    setTransliterationPreview("");
    setToast("");
  }

  function draft(value: string) {
    resetApproval();
    setEdit(value);
    setStatus("Review your wording and confirm before speaking.");
  }

  function clearReview() {
    setNeedsReview(false);
    resetApproval();
    setSug(null);
    setTranscript("");
    setAsr(null);
    setEdit("");
    setProvisional("");
    setShowWritten(false);
    setReplayUrl("");
    transcriptId.current = undefined;
  }

  function cancelPending() {
    work.current?.abort();
    resetApproval();
    setPending("");
    setAllowCloudAsr(false);
    setAllowCloudReasoning(false);
    setStoreRecording(false);
    if (pending === "Processing recording") rec.current.cancel();
    if (pending === "Confirming" || pending === "Rejecting suggestion") setNeedsReview(true);
    setStatus("Cancelled here. Sent requests may still finish. Reload to check saved recordings.");
  }

  useEffect(() => {
    const update = () => setOffline(!navigator.onLine);
    update();
    window.addEventListener("offline", update);
    window.addEventListener("online", update);
    return () => {
      window.removeEventListener("offline", update);
      window.removeEventListener("online", update);
    };
  }, []);

  useEffect(() => {
    if (approvedId) speech.current?.focus();
  }, [approvedId]);

  useEffect(() => {
    if (sug && !reconstructing && document.activeElement?.tagName !== "TEXTAREA") review.current?.focus();
  }, [sug, reconstructing]);

  function stopTimer() {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }

  // Never leave the mic meter or timer running after unmount.
  useEffect(
    () => () => {
      approvalVersion.current++;
      work.current?.abort();
      rec.current.cancel();
      live.current?.cancel();
      live.current = null;
      reconstructionAbort.current?.abort();
      stopTimer();
      meterRef.current?.dispose();
      meterRef.current = null;
    },
    [],
  );

  function showToast(m: string) {
    setToast(m);
  }

  const runPipeline = useCallback(
    async (transcriptId: number, language: string, preserve?: string) => {
      reconstructionAbort.current?.abort();
      const controller = new AbortController();
      reconstructionAbort.current = controller;
      const version = ++approvalVersion.current;
      stopSpeech();
      setPending("");
      setAllowCloudReasoning(false);
      setToast("");
      setStatus("Understanding…");
      setTypedAnswer({});
      setQuestionError(false);
      setReconstructing(true);
      setAllowCloudTranslation(false);
      if (preserve === undefined) {
        setSug(null);
        setEdit("");
      }

      setApprovedId(null);
      setQuestions([]);
      setTranslationNote("");
      setTransliterationPreview("");
      setAnswers({});
      setBlockers([]);
      try {
        const s = (await api.reconstruct(transcriptId, "", allowCloudReasoning, controller.signal)) as Suggestion;
        if (version !== approvalVersion.current || controller.signal.aborted) return;
        setSug(s);
        setEdit(preserve ?? s.proposed_text);
        setNeedsReview(false);
        setDetectedLang(language);
        setStatus(
          s.abstained
            ? "The system is unsure — please check carefully."
            : "Review the suggestion. Nothing has been spoken.",
        );
        if (s.needs_clarification) await loadQuestions(s.suggestion_id);
      } catch (e) {
        if (version === approvalVersion.current && !controller.signal.aborted)
          setStatus("Could not reconstruct. Your original words remain available. Type or use the board.");
      } finally {
        if (version === approvalVersion.current) {
          setReconstructing(false);
          reconstructionAbort.current = null;
          setAllowCloudReasoning(false);
        }
      }
    },
    [allowCloudReasoning],
  );

  function cancelReconstruction() {
    approvalVersion.current += 1;
    reconstructionAbort.current?.abort();
    reconstructionAbort.current = null;
    setReconstructing(false);
    if (!needsReview) setSug(null);
    setApprovedId(null);
    setAllowCloudReasoning(false);
    setStatus("Stopped waiting for reconstruction. Your original words, typing and board remain available.");
  }

  async function loadQuestions(suggestionId: number) {
    const version = approvalVersion.current;
    try {
      const q = (await api.questions(suggestionId)) as {
        questions: ClarifyQuestion[];
        answers: Record<string, unknown>;
        unresolved_blockers: string[];
        audio_url: string;
      };
      if (version !== approvalVersion.current) return;
      setQuestionError(false);
      setQuestions(q.questions || []);
      if (!q.questions?.length) showToast("No clarification questions. Review the text yourself.");
      setAnswers(q.answers || {});
      setBlockers(q.unresolved_blockers || []);
      setReplayUrl(q.audio_url || "");
    } catch {
      if (version !== approvalVersion.current) return;
      setQuestionError(true);
      setQuestions([]);
    }
  }

  async function answer(qid: string, kind: string, value?: string) {
    if (!sug) return;
    resetApproval();
    const version = approvalVersion.current;
    setStatus("Review your answers before confirming.");
    setPending("Saving answer");
    try {
      const r = (await api.answerQuestion(sug.suggestion_id, { question_id: qid, kind, value })) as {
        recorded: unknown;
        unresolved_blockers: string[];
      };
      if (version !== approvalVersion.current) return;
      setAnswers((prev) => ({ ...prev, [qid]: r.recorded }));
      setBlockers(r.unresolved_blockers || []);
      showToast("Answer recorded.");
    } catch (e) {
      if (version === approvalVersion.current) showToast("Could not record your answer. Try again.");
    } finally {
      if (version === approvalVersion.current) setPending("");
    }
  }

  useEffect(() => {
    // Warm up Chrome's async voice list so a matching voice exists by speak time.
    try {
      if (typeof window !== "undefined" && "speechSynthesis" in window) window.speechSynthesis.getVoices();
    } catch {
      /* voice pick degrades honestly */
    }
    (async () => {
      try {
        const prefs = (await api.prefs()) as {
          tts_voice?: string;
          tts_provider?: "device" | "configured";
          tts_pitch?: number;
          tts_volume?: number;
          tts_speed?: number;
          preferred_language?: string;
          output_language?: string;
          script?: string;
        };
        if (!voiceTouched.current) setProvider(prefs.tts_provider ?? "device");
        if (!voiceTouched.current && !languageTouched.current) setVoice(prefs.tts_voice ?? "");
        if (!voiceTouched.current) setPitch(prefs.tts_pitch ?? 1);
        if (!voiceTouched.current) setVolume(prefs.tts_volume ?? 1);
        if (!voiceTouched.current && typeof prefs.tts_speed === "number") setRate(prefs.tts_speed);
        if (!languageTouched.current && ["auto", "en", "hi", "hinglish"].includes(prefs.preferred_language || ""))
          setLang(prefs.preferred_language!);
        if (!languageTouched.current && ["en", "hi", "hinglish"].includes(prefs.output_language || ""))
          setSpeechLang(prefs.output_language!);
        if (!languageTouched.current && ["native", "roman", "mixed"].includes(prefs.script || ""))
          setOutputScript(prefs.script!);
      } catch {
        showToast("Settings unavailable. Check your language and voice before confirming.");
      }
    })();
    void api
      .me()
      .then((me: { display_name?: string; email?: string }) => setDisplayName(me.display_name || me.email || ""))
      .catch(() => {});
    void api
      .vocab()
      .then((v: unknown[]) => setVocabCount(Array.isArray(v) ? v.length : null))
      .catch(() => {});
    void api
      .cards("", true)
      .then((cards: Card[]) => setFavs(cards.slice(0, 4)))
      .catch(() => setFavoritesError(true));
    void api
      .sessionDetail(Number(sessionId))
      .then((detail: { stored_audio?: { id: number }[] }) =>
        setStoredAudioIds((ids) => Array.from(new Set([...ids, ...(detail.stored_audio || []).map((a) => a.id)]))),
      )
      .catch(() => showToast("Could not check stored recordings. Reopen the session to retry."));
  }, [sessionId]);

  useEffect(() => {
    let stale = false;
    const refresh = () => setVoices(localVoices(speechLang).map((v) => v.name));
    setVoices([]);
    setCloud("");
    if (provider === "device") {
      refresh();
      window.speechSynthesis?.addEventListener?.("voiceschanged", refresh);
    }
    void api
      .voices(speechLang)
      .then((r: { voices: string[]; registry: { provider: string; readiness: string }[] }) => {
        if (stale) return;
        const candidate = r.registry[1];
        if (candidate?.readiness === "configured, untested") {
          setCloud(candidate.provider);
          if (provider === "configured") setVoices(r.voices);
        }
      })
      .catch(() => showToast("Cloud voice list unavailable. Try device speech."));
    return () => {
      stale = true;
      window.speechSynthesis?.removeEventListener?.("voiceschanged", refresh);
    };
  }, [speechLang, provider]);

  useEffect(() => {
    setAllowCloudTts(false);
    stopSpeech();
  }, [approvedId, provider, speechLang, voice]);

  useEffect(() => {
    const raw = sessionStorage.getItem("sv_pending_audio");
    if (!raw || !fresh) return;
    sessionStorage.removeItem("sv_pending_audio");
    const controller = new AbortController();
    work.current = controller;
    setPending("Transcribing");
    void (async () => {
      try {
        const { audioId, lang: hint } = JSON.parse(raw);
        if (!Number.isSafeInteger(audioId)) throw new Error();
        const t = (await api.transcribe(audioId, asrLanguageHint(hint), false, controller.signal)) as AsrInfo & {
          transcript_id: number;
          text_original: string;
          reported_language?: string;
          language: string;
        };
        if (controller.signal.aborted) return;
        transcriptId.current = t.transcript_id;
        setTranscript(t.text_original);
        setAsr(t);
        await runPipeline(t.transcript_id, t.reported_language || t.language);
      } catch {
        if (!controller.signal.aborted) {
          setPending("");
          setStatus("Transcription failed. Check your recording or type instead.");
        }
      }
    })();
  }, [fresh, runPipeline]);

  function loadClip(k: ClipKey) {
    setClip(k);
    const c = CLIP_DATA[k];
    clearReview();
    setTyped(c.verbatim);
    setStatus("Demo sample ready — press Understand to run it through the pipeline.");
    showToast(`Loaded demo sample ${k}`);
  }

  const languageHint = asrLanguageHint(lang);

  function selectLanguage(next: "auto" | "en" | "hi" | "hinglish") {
    languageTouched.current = true;
    setAllowCloudTranslation(false);
    setLang(next);
    if (next !== "auto") {
      setSpeechLang(next);
      setVoice("");
    }
    void api
      .patchPrefs({ preferred_language: next, ...(next !== "auto" ? { output_language: next, tts_voice: "" } : {}) })
      .catch(() => showToast("Language selected for this session, but the preference could not be saved."));
  }

  async function record() {
    if (!recording) {
      languageTouched.current = true;
      clearReview();
      setQualityAdvice("");
      setDetectedLang(null);
      setPending("Microphone permission");
      setStatus("Allow microphone access to start recording.");
      const version = approvalVersion.current;
      try {
        await rec.current.start(() => {
          cancelRecording();
          setStatus("Microphone disconnected. Reconnect and record again or type.");
        });
        if (version !== approvalVersion.current) {
          rec.current.cancel();
          return;
        }
        meterRef.current = rec.current.attachMeter();
        setAnalyser(meterRef.current?.analyser ?? null);
        setElapsed(0);
        setRecording(true);
        setStatus("Recording active. Pause or stop when ready.");
      } catch {
        if (version === approvalVersion.current)
          setStatus("Microphone unavailable. Check browser permission and connection, or type.");
      } finally {
        if (version === approvalVersion.current) setPending("");
      }
      return;
    }

    const controller = new AbortController();
    work.current = controller;
    const { signal } = controller;
    setPending("Processing recording");
    setStatus("Preparing audio…");
    setRecording(false);
    setPaused(false);
    setAnalyser(null);
    setStoreRecording(false);
    setAllowCloudAsr(false);
    setAllowCloudReasoning(false);
    let audioId: number | null = null;
    try {
      const blob = await rec.current.stop();
      if (signal.aborted) return;
      const wav = await toWav16kBlob(blob);
      if (signal.aborted) return;
      setStatus("Transcribing…");
      if (storeRecording) {
        const up = await api.uploadAudio(Number(sessionId), wav, true, pauseTolerance, signal);
        if (signal.aborted) return;
        audioId = up.audio_id;
        setQualityAdvice(up.audio_quality?.advice?.[0] || "");
        setStoredAudioIds((ids) => [...ids, up.audio_id]);
      }
      const t = (
        audioId === null
          ? await api.transcribeFile(Number(sessionId), wav, languageHint, allowCloudAsr, pauseTolerance, signal)
          : await api.transcribe(audioId, languageHint, allowCloudAsr, signal)
      ) as AsrInfo & {
        transcript_id: number;
        text_original: string;
        language: string;
        reported_language?: string;
        audio_quality?: { advice?: string[] };
      };
      if (signal.aborted) return;
      if (audioId) setReplayUrl(`/api/v1/audio/sessions/${sessionId}/audio/${audioId}`);
      if (!audioId) setQualityAdvice(t.audio_quality?.advice?.[0] || "");
      transcriptId.current = t.transcript_id;
      setTranscript(t.text_original);
      setAsr(t);
      await runPipeline(t.transcript_id, t.reported_language || t.language);
    } catch {
      if (signal.aborted) return;
      rec.current.cancel();
      setPending("");
      const storage = audioId
        ? "Your recording was kept with consent."
        : storeRecording
          ? "Check history for storage status."
          : "Your recording was not kept.";
      setStatus(`Transcription failed. ${storage} Try again, type or use the board.`);
    }
  }

  useEffect(() => {
    if (!recording || paused) return;
    timerRef.current = setInterval(() => setElapsed((t) => t + 1), 1000);
    return stopTimer;
  }, [recording, paused]);

  function cancelRecording() {
    cancelPending();
    rec.current.cancel();
    stopTimer();
    meterRef.current?.dispose();
    meterRef.current = null;
    setAnalyser(null);
    setRecording(false);
    setPaused(false);
    setElapsed(0);
    setStatus("Recording cancelled. You can record again, type, or use the board.");
  }

  async function startLive() {
    if (locked) return;
    languageTouched.current = true;
    clearReview();
    setAllowCloudAsr(false);
    setAllowCloudReasoning(false);
    setStoreRecording(false);
    setQualityAdvice("");
    setLiveState("CONNECTING");
    setLiveConnection("Connecting");
    setStatus("Connecting. Allow microphone access when prompted.");
    const recorder = new LiveRecorder();
    live.current = recorder;
    recorder.onFailure = () => {
      if (live.current !== recorder) return;
      setLiveState("FAILED");
      setLiveConnection("Disconnected");
      setProvisional("");
      setStatus("Live recording failed. Check microphone access and connection, or type instead.");
      live.current = null;
    };
    recorder.onEvent = (event) => {
      if (live.current !== recorder) return;
      if (event.type === "provisional_transcript" && typeof event.text === "string") setProvisional(event.text);
      if (event.type === "recoverable_error")
        setStatus("Live recognition unavailable. Finish for a final attempt or cancel.");
      if (
        event.type === "final_transcript" &&
        typeof event.transcript_id === "number" &&
        typeof event.text === "string"
      ) {
        setProvisional("");
        setTranscript(event.text);
        setAsr({
          provider: String(event.provider),
          model_version: String(event.model_version),
          fallback: false,
          uncertainty: event.uncertainty as AsrInfo["uncertainty"],
        });
        transcriptId.current = event.transcript_id;
        setLiveState("REVIEW_REQUIRED");
        setLiveConnection("Complete");
        live.current = null;
        void runPipeline(event.transcript_id, String(event.reported_language || event.language || "unknown"));
      }
    };
    try {
      setDetectedLang(null);
      await recorder.start(Number(sessionId), lang, pauseTolerance, allowCloudAsr);
      if (live.current !== recorder) return;
      setLiveState("RECORDING");
      setLiveConnection("Connected");
      setStatus("Live recording active. Finish when ready.");
    } catch {
      recorder.cancel();
      recorder.onFailure("Disconnected");
    }
  }

  function stopLive() {
    live.current?.finalize();
    if (!live.current) return;
    setLiveState("FINALIZING");
    setStatus("Finalizing the recording. Review the result before confirmation.");
  }

  function cancelLive() {
    live.current?.cancel();
    live.current = null;
    setLiveState("IDLE");
    setProvisional("");
    setLiveConnection("Disconnected");
    setStatus("Live recording cancelled. Batch recording, typing, and board remain available.");
  }

  async function understandTyped() {
    if (!typed.trim() || locked) return;
    clearReview();
    languageTouched.current = true;
    setPending("Submitting text");
    setStatus("Submitting text for review…");
    const controller = new AbortController();
    work.current = controller;
    setAllowCloudReasoning(false);
    try {
      const t = (await api.transcribeManual(null, typed, lang, Number(sessionId), controller.signal)) as {
        transcript_id: number;
      };
      if (controller.signal.aborted) return;
      transcriptId.current = t.transcript_id;
      setTranscript(typed);
      await runPipeline(t.transcript_id, lang);
    } catch {
      if (controller.signal.aborted) return;
      setPending("");
      setStatus("Cannot submit text. Check your connection or choose Show message.");
    }
  }

  async function revokeStoredAudio(audioId: number) {
    try {
      await api.revokeAudioStorage(Number(sessionId), audioId);
      setStoredAudioIds((ids) => ids.filter((id) => id !== audioId));
      setReplayUrl("");
      showToast("Recording storage revoked. Transcript remains available.");
    } catch (e) {
      setStatus("Storage revocation failed. Check your connection and retry.");
    }
  }

  async function acceptBackend(kind: "accept" | "edit") {
    if (!sug) {
      showToast("Record or type a sentence first — there is nothing to confirm yet.");
      return;
    }
    if (edit.length > 1000) {
      showToast("Shorten your message to 1,000 characters for speech.");
      return;
    }
    if (blockers.length > 0) {
      showToast(
        `Answer the ${blockers.length} open clarification question${blockers.length > 1 ? "s" : ""} first — speech is blocked until then.`,
      );
      return;
    }
    if (kind === "accept" && edit !== sug.proposed_text) {
      showToast("Your edit differs from the suggestion. Use Confirm my edit to approve the exact words shown.");
      editRef.current?.focus();
      return;
    }
    const version = ++approvalVersion.current;
    stopSpeech();
    setStatus("Checking the exact message…");
    setPending("Confirming");
    setApprovedId(null);
    try {
      const finalText = kind === "accept" ? sug.proposed_text : edit;
      const c = (await api.confirm({
        suggestion_id: sug.suggestion_id,
        final_text: finalText,
        language: speechLang,
        source: kind === "accept" ? "accepted" : "edited",
        save_as_learning: true,
      })) as { approved_message_id: number };
      if (version !== approvalVersion.current) return;
      setNeedsReview(true);
      setConfirmedLanguage(speechLang);
      setApprovedId(c.approved_message_id);

      setStatus("Confirmed. Only this text can now be spoken.");
      setToast("");
    } catch (e) {
      if (version === approvalVersion.current) {
        setNeedsReview(true);
        setStatus("Could not confirm. Refresh the review and check your wording.");
      }
    } finally {
      if (version === approvalVersion.current) setPending("");
    }
  }

  async function reject() {
    if (!sug) return;
    resetApproval();
    const version = approvalVersion.current;
    setStatus("Saving rejection…");
    setPending("Rejecting suggestion");
    try {
      await api.feedback({ suggestion_id: sug.suggestion_id, final_text: transcript, kind: "reject" });
      if (version !== approvalVersion.current) return;
      setStatus("Rejected. Your original words are kept. Nothing was spoken.");
      setSug(null);
    } catch {
      if (version === approvalVersion.current) setStatus("Could not save rejection. Try again or use Show message.");
    } finally {
      if (version === approvalVersion.current) setPending("");
    }
  }

  async function translateForReview() {
    if (!sug || !edit.trim()) return;
    const version = ++approvalVersion.current;
    stopSpeech();
    setStatus("Review the editor before confirming.");
    setPending("Translating");
    setAllowCloudTranslation(false);
    setApprovedId(null);
    setTranslationNote("");
    setTransliterationPreview("");
    try {
      const result = (await api.translate(edit, speechLang, allowCloudTranslation)) as {
        original: string;
        translated: string;
        provider: string;
        translated_available: boolean;
        guard_warnings: string[];
      };
      if (version !== approvalVersion.current) return;
      if (!result.translated_available) {
        setTranslationNote("Translation is unavailable for this phrase. Your original words remain in the editor.");
        return;
      }
      setEdit(result.translated);
      setTranslationNote(
        `Translated suggestion from ${result.provider}. Review the exact text before confirming.${result.guard_warnings.length ? ` Warnings: ${result.guard_warnings.join("; ")}` : ""}`,
      );
    } catch (e) {
      if (version === approvalVersion.current) setTranslationNote("Translation failed. Your words remain unchanged.");
    } finally {
      if (version === approvalVersion.current) setPending("");
    }
  }

  async function showTransliteration() {
    if (!edit.trim() || outputScript === "mixed") return;
    const version = approvalVersion.current;
    setPending("Checking spelling");
    try {
      const result = (await api.transliterate(edit, outputScript as "native" | "roman")) as {
        available: boolean;
        preview: string | null;
        note: string;
      };
      if (version !== approvalVersion.current) return;
      setTransliterationPreview(
        result.available && result.preview
          ? `Spelling preview: ${result.preview}. Review before using. ${result.note}`
          : result.note,
      );
    } catch {
      if (version === approvalVersion.current)
        setTransliterationPreview("Spelling preview unavailable. Your words remain unchanged.");
    } finally {
      if (version === approvalVersion.current) setPending("");
    }
  }

  function speak(preview = false) {
    if (locked || playback.busy || (!preview && !approvedId)) return;
    const external = provider === "configured";
    setAllowCloudTts(false);
    void playSpeech(
      async (signal) => {
        const response = (await api.speech(
          {
            ...(preview ? { language: speechLang } : { approved_message_id: approvedId! }),
            speed: rate,
            voice: external ? voice : "",
            provider,
            expected_provider: external ? cloud : undefined,
            allow_external_processing: external && allowCloudTts,
          },
          signal,
        )) as ConfirmedSpeechResponse;
        if (response.confirmed_language !== speechLang || (!preview && response.confirmed_text !== edit))
          throw new Error("Message changed. Review and confirm again.");
        return response;
      },
      playback.report,
      { voice, rate, volume, pitch, cloud: external },
    );
  }

  function playSample() {
    void playSpeech((signal) => api.example(clip + clipLang, signal), playback.report);
  }

  async function saveVoice() {
    try {
      await api.patchPrefs({
        tts_provider: provider,
        tts_voice: voice,
        tts_speed: rate,
        tts_volume: volume,
        tts_pitch: pitch,
        output_language: speechLang,
      });
      showToast("Speech preferences saved.");
    } catch {
      showToast("Unable to save speech preferences.");
    }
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
      showToast("Could not save. Check your connection and retry.");
    }
  }

  function tapFav(card: Card) {
    void playSpeech((signal) => tapToSpeak(card, signal), playback.report, { rate, volume, pitch });
  }

  const mismatch = !!approvedId && confirmedLanguage !== speechLang;
  const unavailable = locked || playback.busy || (provider === "configured" && (!cloud || !allowCloudTts));
  const button = "bg-surface-container";
  const capture = liveActive || recording || pending === "Microphone permission";
  const stage = approvedId
    ? "speak"
    : sug
      ? "review"
      : reconstructing
        ? "understand"
        : pending
          ? "transcribe"
          : "record";
  const quick = (
    <section className="panel stack" aria-label="Quick phrases">
      <div className="actions">
        <h2>Quick phrases</h2>
        <Link href="/board">Open full board</Link>
      </div>
      <p>
        {favoritesError
          ? "Favorites unavailable. Try opening the board."
          : favs.length
            ? "Tap to confirm and speak the exact phrase. It is saved in history."
            : "Add favorites on the board for one-tap speech here."}
      </p>
      {playback.state !== "Idle" && <p>Speech · {playback.status}</p>}
      {playback.busy && <button onClick={stopSpeech}>Stop phrase</button>}
      <div className="actions">
        {favs.map((c) => (
          <button key={c.id} disabled={locked || playback.busy} onClick={() => tapFav(c)}>
            Speak <span lang={c.language === "hi" ? "hi" : undefined}>{c.phrase}</span>
          </button>
        ))}
      </div>
    </section>
  );

  return (
    <div className="shell stack">
      <div className="actions">
        <h1>Say it your way</h1>

        <button aria-pressed={simple} onClick={() => choose("simple", String(!simple))}>
          Simple mode
        </button>
      </div>
      {warning && <p role="alert">{warning}</p>}
      {offline && <p role="alert">Connection unavailable. Show your typed words here and retry when connected.</p>}
      <div className="notice stack" ref={pendingControls}>
        {(storeRecording || allowCloudAsr || allowCloudReasoning) && (
          <p>
            {storeRecording && "Batch storage on. "} {allowCloudAsr && "External recognition allowed. "}{" "}
            {allowCloudReasoning && "Cloud reconstruction allowed. "}
          </p>
        )}
        <p role="status">
          {pending ? pending + " — " : ""}
          {status}
        </p>
        {toast && <p role="status">{toast}</p>}
        {reconstructing ? (
          <button onClick={cancelReconstruction}>Cancel reconstruction</button>
        ) : (
          pending && !capture && <button onClick={cancelPending}>Stop waiting</button>
        )}
        {playback.busy && (
          <div className="actions">
            <span>Playback · {playback.status}</span>
            <button onClick={stopSpeech}>Stop speech</button>
          </div>
        )}
      </div>
      <section className="panel stack" aria-label="Communicate">
        <div ref={captureControls} className="actions capture-actions">
          {!liveActive && !pending && (
            <button className="action" onClick={record} disabled={reconstructing}>
              {recording ? "Stop recording" : "Start batch recording"}
            </button>
          )}
          {recording && (
            <button
              onClick={() => {
                if (paused) rec.current.resume();
                else rec.current.pause();
                setPaused(!paused);
                setStatus(paused ? "Recording active." : "Recording paused. Resume when ready.");
              }}
            >
              {paused ? "Resume recording" : "Pause recording"}
            </button>
          )}
          {!locked && <button onClick={startLive}>Start live recording</button>}
          {["RECORDING", "PAUSED"].includes(liveState) && (
            <>
              <button
                onClick={() => {
                  const resume = liveState === "PAUSED";
                  if (resume) live.current?.resume();
                  else live.current?.pause();
                  if (!live.current) return;
                  setLiveState(resume ? "RECORDING" : "PAUSED");
                  setStatus(resume ? "Live recording active." : "Live recording paused.");
                }}
              >
                {liveState === "PAUSED" ? "Resume" : "Pause"}
              </button>
              <button className="action" onClick={stopLive}>
                Finish and review
              </button>
            </>
          )}
          {liveActive ? (
            <button onClick={cancelLive}>Cancel live recording</button>
          ) : (
            capture && <button onClick={cancelRecording}>Cancel recording</button>
          )}
        </div>
        {recording && (
          <>
            <span>Recorded time {formatElapsed(elapsed)}</span>
            <Waveform analyser={analyser} active={!paused} label="Microphone level" />
          </>
        )}
        {liveActive && <p>{liveConnection}. Live audio is request-only. Finish within three minutes.</p>}
        {provisional && (
          <div>
            <strong>Provisional recognition — may change</strong>
            <p className="message" lang={messageLang}>
              {provisional}
            </p>
            Finish for a final transcript. These words cannot be spoken.
          </div>
        )}
        <p>Pause anytime. Silence won’t stop recording. Limit 60 seconds of audio.</p>
        {recording && elapsed >= 50 && (
          <p role="status">Near the audio limit. Stop and review, then start another message.</p>
        )}
        {qualityAdvice && <p role="status">{qualityAdvice}</p>}
        <label>
          Type your sentence
          <textarea
            rows={2}
            spellCheck={false}
            autoComplete="off"
            lang={messageLang}
            value={typed}
            onChange={(e) => {
              if (pending === "Submitting text") {
                cancelPending();
                clearReview();
              }
              if (reconstructing && !asr) {
                cancelReconstruction();
                clearReview();
              }
              setTyped(e.target.value);
              setShowWritten(false);
              if (!locked) {
                if (sug || transcript || approvedId || playback.busy) clearReview();
                setStatus("Show your words or choose Understand for suggestions.");
              }
            }}
          />
        </label>
        <div className="actions">
          <button disabled={!typed.trim()} onClick={() => setShowWritten(!showWritten)}>
            {showWritten ? "Hide message" : "Show message"}
          </button>
          <button disabled={!typed.trim() || locked} onClick={understandTyped}>
            Understand
          </button>
        </div>
        {showWritten && (
          <>
            <p className="message notice" lang={messageLang}>
              {typed}
            </p>
            <p>Device speech in {languageLabel(speechLang)} saves this exact message in account history.</p>
            <div className="actions">
              <button
                disabled={locked || playback.busy || typed.length > 1000}
                onClick={() => {
                  void playSpeech(
                    async (signal) => {
                      const response = (await api.authored(typed, speechLang, signal)) as ConfirmedSpeechResponse;
                      if (response.confirmed_text !== typed || response.confirmed_language !== speechLang)
                        throw new Error("Review the message again.");
                      return response;
                    },
                    playback.report,
                    { rate, volume, pitch, voice: provider === "device" ? voice : "" },
                  );
                }}
              >
                Confirm and speak typed words
              </button>
              <button onClick={stopSpeech}>Stop typed speech</button>
            </div>
            {typed.length > 1000 && <p>Use 1,000 characters or fewer for speech.</p>}
          </>
        )}
        {showWritten && <p>Device speech · {playback.status}</p>}
        <p>
          Show message displays your words here. Understand sends your words for suggestions and saves them in history.
        </p>
      </section>
      {simple && quick}
      <details open={!simple} key={simple ? "minimal" : "standard"}>
        <summary>Language and recording settings · {languageLabel(lang)}</summary>
        <fieldset className="stack mt-4" disabled={locked}>
          <legend>Input language</legend>
          <div className="actions" role="group" aria-label="Language you will speak">
            {COMMUNICATION_LANGUAGES.map(({ id, label }) => (
              <button
                key={id}
                type="button"
                onClick={() => selectLanguage(id)}
                disabled={locked}
                lang={id === "hi" ? "hi" : undefined}
                aria-pressed={lang === id}
                className={`min-h-[48px] px-4 rounded-full font-semibold text-label-sm font-label-sm disabled:opacity-50 ${lang === id ? "bg-primary text-on-primary" : "bg-surface-container-high text-on-surface-variant"}`}
              >
                {label}
              </button>
            ))}
          </div>
          <details className="text-sm text-on-surface-variant">
            <summary className="min-h-[44px] cursor-pointer py-2">Writing and speech preferences</summary>
            <div className="flex flex-wrap gap-3 py-2">
              <label>
                Speech language
                <select
                  aria-label="Language for confirmed speech"
                  value={speechLang}
                  onChange={(e) => {
                    languageTouched.current = true;
                    setAllowCloudTranslation(false);
                    setSpeechLang(e.target.value);
                    setVoice("");
                    void api
                      .patchPrefs({ output_language: e.target.value, tts_voice: "" })
                      .catch(() => showToast("Speech language selected for this session; saving failed."));
                  }}
                  className="min-h-[48px] rounded-lg bg-surface-container-high px-3"
                >
                  {COMMUNICATION_LANGUAGES.filter((item) => item.id !== "auto").map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Preferred writing script
                <select
                  aria-label="Preferred writing script"
                  value={outputScript}
                  onChange={(e) => {
                    languageTouched.current = true;
                    setTransliterationPreview("");
                    setOutputScript(e.target.value);
                    void api
                      .patchPrefs({ script: e.target.value })
                      .catch(() => showToast("Writing preference selected for this session; saving failed."));
                  }}
                  className="min-h-[48px] rounded-lg bg-surface-container-high px-3"
                >
                  <option value="mixed">Keep mixed scripts</option>
                  <option value="native">Devanagari preferred</option>
                  <option value="roman">Roman preferred</option>
                </select>
              </label>
            </div>
            <p>Writing preference is advisory. Review and edit the exact text before confirming speech.</p>
          </details>
          <details className="panel">
            <summary>Recording options and permissions</summary>
            <div className="stack mt-4">
              <label>
                Pause tolerance for activity notes
                <select value={pauseTolerance} onChange={(e) => setPauseTolerance(Number(e.target.value))}>
                  {[2, 4, 8].map((n) => (
                    <option key={n} value={n}>
                      {n} seconds
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <input type="checkbox" checked={storeRecording} onChange={(e) => setStoreRecording(e.target.checked)} />
                Keep my next recording for replay and history (batch only, up to 30 days). I can revoke this later.
              </label>
              <label>
                <input type="checkbox" checked={allowCloudAsr} onChange={(e) => setAllowCloudAsr(e.target.checked)} />
                Allow external speech recognition for the next recording.
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={allowCloudReasoning}
                  onChange={(e) => setAllowCloudReasoning(e.target.checked)}
                />
                Allow the configured cloud provider to reconstruct my next transcript using approved context.
              </label>
            </div>
          </details>
        </fieldset>
      </details>
      <p>Audio storage is optional. Transcripts stay in history.</p>
      {storedAudioIds.map((id) => (
        <button key={id} onClick={() => revokeStoredAudio(id)}>
          Revoke storage for recording {id}
        </button>
      ))}

      {transcript && (
        <section className="panel stack" ref={review} tabIndex={-1} aria-label="Review message">
          <h2>{asr ? "Original final transcript" : "Original typed words"}</h2>
          <p className="message" lang={detectedLang === "hi" ? "hi" : detectedLang === "en" ? "en" : messageLang}>
            {transcript}
          </p>
          {asr?.fallback && <p>Typed fallback. No speech recognition ran.</p>}
          {asr?.uncertainty
            ?.filter((u) => u.severity !== "info")
            .map((u, i) => (
              <p key={i} className="notice">
                Check recognition — {u.message}
              </p>
            ))}
          {detectedLang && detectedLang !== lang && (
            <p>Reported language is {languageLabel(detectedLang)}. Check your language and wording.</p>
          )}
          {sug && (
            <>
              <h2>Suggested reconstruction</h2>
              <p className="message" lang={messageLang}>
                {sug.proposed_text}
              </p>
              <p className="notice">
                {sug.abstained ? "Unsure. Check your original words." : "Check for changes in meaning."} Risk flag —{" "}
                {sug.meaning_risk} (heuristic). {sug.explanation}
              </p>
              {sug.changed_words?.map((change, i) => (
                <p key={i}>
                  Check <mark>{change.from}</mark> → <mark>{change.to}</mark> · {change.reason}
                </p>
              ))}
              {sug.candidates?.some((c) => c.guards?.length) && (
                <p>Alternative readings may change important words. Review the flagged readings below.</p>
              )}
            </>
          )}
          <details>
            <summary>Evidence and word changes</summary>
            {asr && (
              <p>
                Recognition by {asr.provider} {asr.model_version}. No calibrated correctness score.
              </p>
            )}
            {sug && (
              <>
                <p>Suggestion by {sug.provider}. Removed words are crossed out. Additions are underlined.</p>
                <DiffView original={transcript} proposed={sug.proposed_text} />
              </>
            )}
          </details>
          {!sug && !locked && transcriptId.current && (
            <button
              onClick={() => {
                if (transcriptId.current) void runPipeline(transcriptId.current, detectedLang || lang);
              }}
            >
              Request a new suggestion
            </button>
          )}
          {replayUrl && !locked && storedAudioIds.includes(Number(replayUrl.split("/").pop())) && (
            <OriginalAudio key={replayUrl} path={replayUrl} />
          )}
          {sug && (
            <fieldset disabled={locked} className="stack">
              <legend>Review before confirming</legend>
              <label>
                Edit suggestion
                <textarea
                  spellCheck={false}
                  autoComplete="off"
                  ref={editRef}
                  rows={3}
                  className="message"
                  lang={speechLang === "hi" ? "hi" : undefined}
                  value={edit}
                  onChange={(e) => draft(e.target.value)}
                />
              </label>
              <div className="actions">
                <button
                  onClick={() => {
                    draft(transcript);
                    editRef.current?.focus();
                  }}
                >
                  Keep original
                </button>
                <button
                  onClick={() => {
                    draft(sug.proposed_text);
                    editRef.current?.focus();
                  }}
                >
                  Use suggestion
                </button>
                <button onClick={reject}>Reject suggestion</button>
              </div>
              <div className="actions">
                {outputScript !== "mixed" && (
                  <button
                    type="button"
                    onClick={() => void showTransliteration()}
                    className="min-h-[48px] px-4 rounded-xl bg-surface-container font-semibold self-start"
                  >
                    Show {outputScript === "roman" ? "Roman" : "Devanagari"} spelling preview
                  </button>
                )}
                {transliterationPreview && <p role="status">{transliterationPreview}</p>}
                <button
                  type="button"
                  onClick={() => void translateForReview()}
                  disabled={reconstructing}
                  className="min-h-[48px] px-4 rounded-xl bg-surface-container font-semibold self-start"
                >
                  Translate editor to {languageLabel(speechLang)} for review
                </button>
                <label className="flex items-start gap-2">
                  <input
                    type="checkbox"
                    checked={allowCloudTranslation}
                    onChange={(e) => setAllowCloudTranslation(e.target.checked)}
                  />
                  Allow this text to be sent to the configured cloud translation provider for this request
                </label>
                {translationNote && <p role="status">{translationNote}</p>}
              </div>
              <CandidatesPanel
                candidates={sug.candidates}
                onUse={(t) => {
                  draft(t);
                  editRef.current?.focus();
                }}
              />
              <button
                onClick={async () => {
                  setPending("Checking questions");
                  const version = approvalVersion.current;
                  await loadQuestions(sug.suggestion_id);
                  if (version === approvalVersion.current) setPending("");
                }}
              >
                Check for clarification questions
              </button>
              {questionError && <p role="alert">Questions unavailable. Retry the check before confirming.</p>}
              {(sug.needs_clarification || questions.length > 0) && (
                <section className="stack" aria-label="Clarification">
                  <h2>Check uncertain words</h2>
                  <p>{blockers.length} questions block confirmation. Answer or skip where allowed.</p>

                  {questions.map((q) => (
                    <div key={q.id} className="bg-surface-container-lowest rounded-lg p-space-md flex flex-col gap-2">
                      <p className="font-label-lg text-label-lg font-semibold text-on-surface">{q.question}</p>
                      {answers[q.id] !== undefined && (
                        <p className="font-body-sm text-body-sm text-primary">Answered — thank you.</p>
                      )}
                      {answers[q.id] === undefined && (
                        <>
                          <div className="flex flex-wrap gap-2">
                            {q.options.map((o) => (
                              <button
                                key={o.id}
                                onClick={() => answer(q.id, "select", o.id)}
                                className="min-h-[52px] px-4 rounded-xl bg-surface-container-high font-semibold"
                                title={o.source}
                              >
                                {o.label}
                              </button>
                            ))}
                          </div>
                          <div className="flex flex-col sm:flex-row gap-2">
                            <input
                              aria-label={`Type your answer for: ${q.question}`}
                              className="flex-1 rounded-lg px-3 py-2 min-h-[52px] bg-surface-container border border-surface-container-high"
                              placeholder="Or type the right word…"
                              value={typedAnswer[q.id] || ""}
                              onChange={(e) => setTypedAnswer((p) => ({ ...p, [q.id]: e.target.value }))}
                            />
                            <button
                              onClick={() => answer(q.id, "type", typedAnswer[q.id])}
                              className="min-h-[52px] px-4 rounded-xl bg-surface-container-high font-semibold"
                            >
                              Send
                            </button>
                            <button
                              onClick={() => answer(q.id, "skip")}
                              className="min-h-[52px] px-4 rounded-xl font-semibold opacity-70"
                            >
                              Skip (keep uncertain)
                            </button>
                          </div>
                        </>
                      )}
                    </div>
                  ))}
                  {blockers.length === 0 && questions.length > 0 && (
                    <button
                      onClick={() => {
                        const tid = transcriptId.current;
                        if (tid) runPipeline(tid, detectedLang || lang);
                      }}
                      className="min-h-[56px] px-space-lg rounded-xl bg-primary text-on-primary font-bold self-start"
                    >
                      Re-check with my answers
                    </button>
                  )}
                </section>
              )}
              {needsReview && !approvedId && (
                <div className="notice stack">
                  <p>Refresh the review to confirm again. Your edit stays in the editor.</p>
                  <button
                    onClick={() => {
                      if (transcriptId.current) void runPipeline(transcriptId.current, detectedLang || lang, edit);
                    }}
                  >
                    Refresh review
                  </button>
                </div>
              )}
              {edit.length > 1000 && <p role="alert">Shorten your message to 1,000 characters for speech.</p>}
              <div className="actions">
                <button
                  disabled={!!blockers.length || questionError || needsReview || !!approvedId}
                  className={edit === sug.proposed_text ? "action" : ""}
                  onClick={() => acceptBackend("accept")}
                >
                  Accept suggestion
                </button>
                <button
                  disabled={!edit.trim() || !!blockers.length || questionError || needsReview || !!approvedId}
                  className={edit !== sug.proposed_text ? "action" : ""}
                  onClick={() => acceptBackend("edit")}
                >
                  Confirm my edit
                </button>
                <button onClick={savePhrase}>Save to vocabulary</button>
              </div>
              <p>Accept confirms the unchanged suggestion. Confirm my edit approves exactly what is in the editor.</p>
            </fieldset>
          )}
        </section>
      )}

      <section className="panel stack" ref={speech} tabIndex={-1} aria-label="Speech output">
        <h2>Speech output · {languageLabel(speechLang)}</h2>
        {approvedId && (
          <>
            <strong>Confirmed — only this text can be spoken</strong>
            <p className="message notice" lang={speechLang === "hi" ? "hi" : undefined}>
              {edit}
            </p>
          </>
        )}
        {mismatch && (
          <p role="alert">
            Choose {languageLabel(confirmedLanguage)} again or start a new message to confirm another language.
          </p>
        )}
        <p role="status">Speech — {playback.status}</p>
        <div className="flex flex-wrap gap-3">
          <button className="action" onClick={() => speak()} disabled={!approvedId || mismatch || unavailable}>
            {approvedId ? "Speak confirmed text" : "Speak (locked until confirmed)"}
          </button>
          <button className={button} disabled={!approvedId || mismatch || unavailable} onClick={() => speak()}>
            Repeat confirmed message
          </button>
          {playback.state === "Playing" && (
            <button className={button} onClick={pauseSpeech}>
              Pause speech
            </button>
          )}
          {playback.state === "Paused" && (
            <button className={button} onClick={resumeSpeech}>
              Resume speech
            </button>
          )}
          <button ref={stopButton} className={button} onClick={stopSpeech}>
            Stop
          </button>
        </div>
        {provider === "device" && !voices.length && (
          <p>No local voice found. Install a matching voice or show the written message.</p>
        )}
        {speechLang !== "en" && <p>Hindi and mixed pronunciation are unverified. Check the written message.</p>}
        <details key={simple ? "simple" : "full"} open={!simple}>
          <summary>Voice and speed</summary>
          <div className="stack mt-4">
            <div className="actions">
              <label>
                Provider{" "}
                <select
                  className={button}
                  value={provider}
                  onChange={(e) => {
                    voiceTouched.current = true;
                    setProvider(e.target.value === "device" ? "device" : "configured");
                    setVoice("");
                  }}
                >
                  <option value="device">Device only</option>
                  <option value="configured" disabled={!cloud}>
                    {cloud || "Cloud unavailable"}
                  </option>
                </select>
              </label>
              <label>
                Voice{" "}
                <select
                  aria-label="Voice"
                  className={button}
                  value={voice}
                  onChange={(e) => {
                    voiceTouched.current = true;
                    setVoice(e.target.value);
                  }}
                >
                  <option value="">Automatic</option>
                  {voice && !voices.includes(voice) && (
                    <option disabled value={voice}>
                      Unavailable — choose again
                    </option>
                  )}
                  {voices.map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              </label>
              <button className={button} disabled={unavailable} onClick={() => speak(true)}>
                Preview fixed sample
              </button>
              <button className={button} onClick={saveVoice}>
                Save speech preferences
              </button>
            </div>
            {provider === "configured" && (
              <p>Cloud voices are candidates. Availability and pronunciation have not been verified.</p>
            )}

            {speechLang === "hinglish" && (
              <p>
                Hinglish requires a Hindi voice. Mixed pronunciation is unverified. Show the exact words if unclear.
              </p>
            )}
            <div className="columns">
              {(
                [
                  ["Speaking speed", rate, setRate],
                  ["Volume", volume, setVolume],
                  ["Pitch", pitch, setPitch],
                ] as const
              ).map(([label, value, update]) => (
                <label key={label}>
                  {label} {value.toFixed(2)}
                  <input
                    className="block w-full min-h-[48px]"
                    aria-label={label}
                    type="range"
                    min={label === "Volume" ? 0 : 0.5}
                    max={label === "Volume" ? 1 : 2}
                    step={0.05}
                    disabled={label === "Pitch" && provider !== "device"}
                    value={value}
                    onChange={(e) => {
                      voiceTouched.current = true;
                      update(Number(e.target.value));
                    }}
                  />
                </label>
              ))}
            </div>
            <p>
              Device pitch and pause depend on the installed voice. Stop cancels playback here. Remote processing may
              continue.
            </p>
            {provider === "configured" && (
              <label>
                <input type="checkbox" checked={allowCloudTts} onChange={(e) => setAllowCloudTts(e.target.checked)} />{" "}
                Allow {cloud} to process the next sample or confirmed message once.
              </label>
            )}
          </div>
        </details>
      </section>
      {!simple && quick}
      <details>
        <summary>Samples and progress</summary>
        <StageStepper stage={stage} />
        <p>
          {displayName} · {vocabCount ?? "—"} saved words
        </p>
        <fieldset disabled={locked}>
          <aside
            aria-label="Demo sample clips"
            className="w-full bg-surface-container-high px-margin py-space-sm flex flex-wrap items-center justify-between gap-space-md"
          >
            <div className="flex items-center gap-space-sm min-w-0">
              <div className="flex flex-col min-w-0">
                <span className="font-label-sm text-label-sm text-primary uppercase font-bold tracking-wider">
                  Samples (demo text, not your words)
                </span>
                <span className="font-body-sm text-body-sm text-on-surface">
                  Loading a sample fills the type box so you can run the real pipeline on it.
                </span>
              </div>
            </div>
            <div
              className="flex w-full min-w-0 max-w-full items-center gap-space-xs flex-wrap py-1 lg:w-auto"
              role="group"
              aria-label="Sample clips"
            >
              <span className="font-label-sm text-label-sm text-on-surface-variant hidden lg:inline mr-space-xs">
                Load sample:
              </span>
              {(Object.keys(CLIP_DATA) as ClipKey[]).map((k) => (
                <button
                  key={k}
                  onClick={() => loadClip(k)}
                  className={`min-h-[44px] px-space-md py-space-xs rounded-full text-label-sm font-label-sm ${clip === k ? "bg-surface text-on-surface" : "bg-surface-container text-on-surface-variant hover:text-on-surface"}`}
                >
                  <span>{CLIP_DATA[k].label}</span>
                </button>
              ))}
              <button
                disabled={playback.busy}
                onClick={playSample}
                className="min-h-[44px] px-space-md py-space-xs rounded-full text-label-sm font-label-sm bg-surface-container"
              >
                Play sample aloud
              </button>
              <span className="font-label-sm text-label-sm text-on-surface-variant hidden lg:inline">Sample text:</span>
              {(["en", "hi"] as const).map((l) => (
                <button
                  key={l}
                  onClick={() => setClipLang(l)}
                  aria-pressed={clipLang === l}
                  className={`min-h-[44px] px-3 rounded-full text-label-sm font-label-sm ${clipLang === l ? "bg-primary text-on-primary" : "bg-surface-container"}`}
                >
                  {l === "en" ? "EN" : "हिं"}
                </button>
              ))}
            </div>
          </aside>
        </fieldset>
      </details>
    </div>
  );
}
