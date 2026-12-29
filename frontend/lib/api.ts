export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Pin each loaded page to its first account until a deliberate sign-in or reload.
let pageSession: string | null | undefined;
function token(): string | null {
  if (typeof window === "undefined") return null;
  try {
    localStorage.removeItem("sv_token");
    const active = localStorage.getItem("sv_session");
    if (pageSession === undefined) pageSession = active;
    return pageSession === active ? active : null;
  } catch { return null; }
}

export function apiErrorMessage(data: unknown, status: number): string {
  const error = (data as { error?: unknown } | null)?.error;
  if (error && typeof error === "object" && "message" in error &&
      typeof (error as { message: unknown }).message === "string")
    return (error as { message: string }).message;
  const detail = (data as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (detail && typeof detail === "object" && "message" in detail &&
      typeof (detail as { message: unknown }).message === "string")
    return (detail as { message: string }).message;
  return `Request failed (HTTP ${status}).`;
}

export function setToken(t: string | null) {
  if (typeof window === "undefined") return;
  if (token() !== t) {
    window.dispatchEvent(new Event("sv-account-change"));
    try { sessionStorage.removeItem("sv_pending_audio"); } catch {}
  }
  if (t) localStorage.setItem("sv_session", t);
  else localStorage.removeItem("sv_session");
  pageSession = t;
}

export function loggedIn(): boolean {
  return !!token();
}

export class ApiFailure extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
  }
}

async function req(path: string, opts: RequestInit = {}) {
  const headers: Record<string, string> = { ...(opts.headers as Record<string, string>) };
  const t = token();
  headers["X-SV-Browser"] = "1";
  if (t) headers["X-SV-Session"] = t;
  if (opts.body && typeof opts.body === "string" && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch(`${API_URL}${path}`, { ...opts, headers, credentials: "include", cache: "no-store", redirect: "error" }).catch(() => {
    if (opts.signal?.aborted) throw new DOMException("Cancelled", "AbortError");
    throw new Error("Connection unavailable. Check your network and try again.");
  });
  if (res.status === 401 && t && token() === t && typeof window !== "undefined") {
    setToken(null);
    if (!window.location.pathname.startsWith("/login")) window.location.href = "/login?expired=1";
  }
  const text = await res.text();
  if (t && token() !== t) throw new Error("Account changed. Reopen your session.");
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    if (res.ok) throw new Error("Unexpected response. Please retry.");
  }
  if (!res.ok) {
    const code = (data as { error?: { code?: unknown } } | null)?.error?.code;
    throw new ApiFailure(res.status, typeof code === "string" ? code : "", res.status === 401 ? "Please check your sign-in details and try again."
      : res.status === 403 ? "Permission unavailable. Check your settings before retrying."
      : res.status === 422 ? "Check the entered values and try again."
      : res.status === 429 ? "Too many requests. Please try again shortly."
      : "Request failed. Check your connection and try again.");
  }
  if (path === "/api/v1/auth/login" || path === "/api/v1/auth/register") {
    const session = data as { token_type?: string; access_token?: string };
    if (session?.token_type !== "session" || !/^[0-9a-f]{64}$/.test(session.access_token || ""))
      throw new Error("Secure sign-in unavailable. Check the server version.");
  }
  return data as never;
}

export type SpeechOption = {
  id: string;
  label: string;
  model: string;
  configured: boolean;
  external: boolean;
};
export type SpeechOptionsList = {
  asr: SpeechOption[];
  reasoning: SpeechOption[];
  default_asr: string;
  default_reasoning?: string;
};

export const api = {
  speechOptions: (signal?: AbortSignal) => req("/api/v1/speech/options", { signal }) as Promise<SpeechOptionsList>,
  commandAudio: (pcm: Blob, signal: AbortSignal) => req("/api/v1/speech/command", {
    method: "POST", body: pcm, signal, headers: { "Content-Type": "application/octet-stream" },
  }) as Promise<{command: unknown}>,
  logout: () => req("/api/v1/auth/logout", { method: "POST" }),
  register: (email: string, password: string, display_name = "") =>
    req("/api/v1/auth/register", { method: "POST", body: JSON.stringify({ email, password, display_name }) }),
  login: (email: string, password: string) =>
    req("/api/v1/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  me: () => req("/api/v1/auth/me"),
  createSession: (title: string, language = "en") =>
    req("/api/v1/audio/sessions", { method: "POST", body: JSON.stringify({ title, language }) }),
  streamTicket: (sessionId: number) =>
    req(`/api/v1/audio/sessions/${sessionId}/stream-ticket`, { method: "POST" }),
  originalAudio: async (path: string, signal: AbortSignal) => {
    const t = token();
    if (!t || !/^\/api\/v1\/audio\/sessions\/\d+\/audio\/\d+$/.test(path)) throw new Error("Unavailable");
    const response = await fetch(API_URL + path, { signal, redirect: "error", cache: "no-store",
      credentials: "include", headers: { "X-SV-Session": t } });
    if (!response.ok || token() !== t) throw new Error("Unavailable");
    return response.blob();
  },
  uploadAudio: async (sessionId: number, blob: Blob, storageConsent: boolean, pauseToleranceS = 2, signal?: AbortSignal, retentionDays?: number) => {
    if (!storageConsent) throw new Error("Recording storage requires your permission.");
    return req(`/api/v1/audio/sessions/${sessionId}/audio?pause_tolerance_s=${pauseToleranceS}${retentionDays ? `&expected_retention_days=${retentionDays}` : ""}`, {
      method: "POST", signal, body: blob,
      headers: { "Content-Type": blob.type || "audio/wav", "X-Audio-Storage-Consent": "true" },
    }) as Promise<{audio_id:number; audio_quality?:{advice?:string[]}}>;
  },
  transcribeFile: (sessionId: number, blob: Blob, languageHint = "auto", allowExternalProcessing = false,
                   pauseToleranceS = 2, signal?: AbortSignal, asrProvider?: string, enhanceAudio = false,
                   checkShort = false) => {
    const form = new FormData();
    form.append("file", blob, "recording.wav");
    const params = new URLSearchParams({
      session_id: String(sessionId), language_hint: languageHint,
      allow_external_processing: String(allowExternalProcessing), pause_tolerance_s: String(pauseToleranceS),
      enhance_audio: String(enhanceAudio),
    });
    if (asrProvider) params.set("asr_provider", asrProvider);
    if (checkShort) params.set("check_short", "true");
    return req(`/api/v1/transcription/file?${params}`, {
      method: "POST", signal, body: form,
    });
  },
  transcribe: (audio_id: number, language_hint = "auto", allowExternalProcessing = false,
               signal?: AbortSignal, asr_provider?: string, enhance_audio = false, check_short = false) =>
    req("/api/v1/transcription", { signal, method: "POST", body: JSON.stringify({ audio_id, language_hint,
      allow_external_processing: allowExternalProcessing, asr_provider, enhance_audio, check_short }) }),
  transcribeManual: (audioId: number | null, manualTranscript: string, language = "en", sessionId?: number, signal?: AbortSignal) =>
    req(`/api/v1/transcription/manual?${audioId === null ? `session_id=${sessionId}` : `audio_id=${audioId}`}&language=${language}`, { method: "POST", signal, body: JSON.stringify({typed_text: manualTranscript}) }),
  revokeAudioStorage: (sessionId: number, audioId: number) =>
    req(`/api/v1/audio/sessions/${sessionId}/audio/${audioId}/storage`, { method: "DELETE" }),
  reconstruct: (transcript_id: number, user_request = "", allowExternalProcessing = false,
                signal?: AbortSignal, reasoning_provider?: string) =>
    req("/api/v1/reconstruction", { method: "POST", body: JSON.stringify({ transcript_id, user_request,
      allow_external_processing: allowExternalProcessing, local_only: !allowExternalProcessing,
      reasoning_provider }), signal }),
  alternatives: (transcript_id: number) =>
    req("/api/v1/reconstruction/alternatives", { method: "POST", body: JSON.stringify({ transcript_id }) }),
  clarify: (suggestion_id: number) => req(`/api/v1/reconstruction/clarify/${suggestion_id}`, { method: "POST" }),
  confirm: (payload: { suggestion_id?: number; transcript_id?: number; final_text: string; language: string; source?: string; save_as_learning?: boolean; review_revision?: string }) =>
    req("/api/v1/confirmation", { method: "POST", body: JSON.stringify(payload) }),
  feedback: (payload: { suggestion_id?: number; transcript_id?: number; final_text: string; kind?: string; save?: boolean }) =>
    req("/api/v1/feedback", { method: "POST", body: JSON.stringify(payload) }),
  stats: () => req("/api/v1/feedback/stats"),
  speech: (body: SpeechOptions, signal: AbortSignal) =>
    req(body.approved_message_id ? "/api/v1/speech/synthesize" : "/api/v1/speech/preview",
      { method: "POST", body: JSON.stringify(body), signal }),
  authored: (final_text: string, language: string, signal: AbortSignal) =>
    req("/api/v1/speech/authored", { method: "POST", signal, body: JSON.stringify({ final_text, language, confirm: true }) }),
  example: (key: string, signal: AbortSignal) => req("/api/v1/speech/examples/" + encodeURIComponent(key), {signal}) as Promise<ConfirmedSpeechResponse>,
  voices: (language: string) => req(`/api/v1/speech/voices?language=${language}`),
  sessions: () => req("/api/v1/sessions"),
  sessionDetail: (id: number) => req(`/api/v1/sessions/${id}`),
  calibration: () => req("/api/v1/calibration"),
  saveCalibration: (payload: Record<string, unknown>) => req("/api/v1/calibration", { method: "POST", body: JSON.stringify(payload) }),
  calibrationConsent: (id: number, granted: boolean) => req(`/api/v1/calibration/${id}/training-consent`, { method: "PATCH", body: JSON.stringify({ granted }) }),
  deleteCalibration: (id: number) => req(`/api/v1/calibration/${id}`, { method: "DELETE" }),
  editVocab: (id: number, payload: Record<string, unknown>) => req(`/api/v1/vocabulary/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  addCorrection: (original_text: string, corrected_text: string) => req("/api/v1/personalization/corrections", { method: "POST", body: JSON.stringify({ original_text, corrected_text, confirmed: true }) }),
  editCorrection: (id: number, corrected_text: string) => req(`/api/v1/personalization/corrections/${id}`, { method: "PATCH", body: JSON.stringify({ corrected_text, confirmed: true }) }),
  deleteCorrection: (id: number) => req(`/api/v1/personalization/corrections/${id}`, { method: "DELETE" }),
  vocab: () => req("/api/v1/vocabulary"),
  addVocab: (term: string, language = "en", category = "word") =>
    req("/api/v1/vocabulary", { method: "POST", body: JSON.stringify({ term, language, category }) }),
  delVocab: (id: number) => req(`/api/v1/vocabulary/${id}`, { method: "DELETE" }),
  memory: () => req("/api/v1/memory"),
  addMemory: (content: string, kind = "phrase", language = "en") =>
    req("/api/v1/memory", { method: "POST", body: JSON.stringify({ content, kind, language }) }),
  delMemory: (id: number) => req(`/api/v1/memory/${id}`, { method: "DELETE" }),
  prefs: () => req("/api/v1/preferences"),
  patchPrefs: (p: Record<string, unknown>) => req("/api/v1/preferences", { method: "PATCH", body: JSON.stringify(p) }),
  translate: (text: string, target: string, allowExternalProcessing = false) =>
    req("/api/v1/languages/translate", { method: "POST", body: JSON.stringify({ text, target, allow_external_processing: allowExternalProcessing }) }),
  transliterate: (text: string, targetScript: "native" | "roman") =>
    req("/api/v1/languages/transliterate", { method: "POST", body: JSON.stringify({ text, target_script: targetScript }) }),
  pipelineDemo: (transcript: string) =>
    req("/api/v1/evaluation/pipeline-demo", { method: "POST", body: JSON.stringify({ transcript }) }),
  review: () => req("/api/v1/personalization/review"),
  cards: (category = "", favorites = false) =>
    req(`/api/v1/cards${category ? `?category=${encodeURIComponent(category)}` : ""}${favorites ? `${category ? "&" : "?"}favorites=true` : ""}`),
  addCard: (payload: { label: string; phrase: string; language?: string; emoji?: string; category?: string; label_native?: string }) =>
    req("/api/v1/cards", { method: "POST", body: JSON.stringify(payload) }),
  patchCard: (id: number, payload: Record<string, unknown>) =>
    req(`/api/v1/cards/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  delCard: (id: number) => req(`/api/v1/cards/${id}`, { method: "DELETE" }),
  speakCard: (id: number, phrase: string, language: string, signal?: AbortSignal) =>
    req(`/api/v1/cards/${id}/speak`, { signal, method: "POST", body: JSON.stringify({phrase, language}) }),
  messages: (before?: number) => req(`/api/v1/history/messages${before ? "?before=" + before : ""}`),
  questions: (suggestion_id: number) => req(`/api/v1/reconstruction/questions/${suggestion_id}`),
  answerQuestion: (suggestion_id: number, payload: { question_id: string; kind: string; value?: string; draft?: string; review_revision?: string }) =>
    req(`/api/v1/reconstruction/questions/${suggestion_id}/answer`, { method: "POST", body: JSON.stringify(payload) }),
  addVocabPhrase: (phrase: string, language = "en") =>
    req("/api/v1/vocabulary", { method: "POST", body: JSON.stringify({ term: phrase, language, category: "phrase" }) }),
  exportData: () => req("/api/v1/account/data", { method: "POST" }),
  deleteData: () => req("/api/v1/account/data", { method: "DELETE" }),
};

export function speechLang(lang: string): string {
  return lang === "hi" ? "hi-IN" : lang === "hinglish" ? "hi-IN" : "en-IN";
}

export type SpeakResult = { ok: boolean; voiceMatched: boolean | null; lang: string };

export type ConfirmedSpeechResponse = {
  provider?: string;
  audio_url: string;
  fallback: boolean;
  confirmed_text: string;
  confirmed_language: string;
};

/** Device speech may use only the text returned by the gated server path. */
export function confirmedSpeechText(response: ConfirmedSpeechResponse): string {
  if (typeof response.confirmed_text !== "string" || !response.confirmed_text.trim())
    throw new Error("The server did not return confirmed text; speech was stopped.");
  return response.confirmed_text;
}

export type BrowserVoiceLike = { name: string; lang: string };

function voiceScore(v: BrowserVoiceLike, tag: string): number {
  const name = (v.name || "").toLowerCase();
  let s = 0;
  // Exact locale first: keeps the Indian-English accent instead of US/UK.
  if ((v.lang || "").toLowerCase() === tag.toLowerCase()) s += 4;
  // Network / neural voices sound human; legacy SAPI + eSpeak sound robotic.
  if (name.includes("google")) s += 5;
  if (name.includes("natural")) s += 5;
  if (name.includes("neural") || name.includes("online") || name.includes("samantha")) s += 3;
  if (name.includes("espeak") || name.includes("robot")) s -= 10;
  if (name.includes("desktop")) s -= 5;
  return s;
}

/** Best voice for a BCP-47 tag. Ties keep list order, so single-voice
 *  devices behave exactly as before. Pure function — unit tested. */
export function pickBrowserVoice(voices: BrowserVoiceLike[], tag: string): BrowserVoiceLike | null {
  const prefix = tag.slice(0, 2).toLowerCase();
  const pool = voices.filter((v) => (v.lang || "").toLowerCase().startsWith(prefix));
  if (pool.length === 0) return null;
  let best = pool[0];
  let bestScore = -Infinity;
  for (const v of pool) {
    const s = voiceScore(v, tag);
    if (s > bestScore) { best = v; bestScore = s; }
  }
  return best;
}

export type SpeechOptions = {
  prefer_browser?: boolean;
  provider: "device" | "configured";
  expected_provider?: string;
  voice: string;
  speed: number;
  allow_external_processing: boolean;
  approved_message_id?: number;
  language?: string;
};
