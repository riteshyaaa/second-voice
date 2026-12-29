export type RecordingCommand = "start" | "new" | "stop" | "cancel";

// Match the whole utterance. In particular, "don't cancel recording" is dictation.
export function recordingCommand(text: string): RecordingCommand | null {
  const words = text.toLowerCase().replace(/[.,!?;:]/g, " ").trim().replace(/\s+/g, " ");
  const match = /^(?:please )?(start|stop|cancel) (?:(?:the|a|my) )?(new )?recording(?: please)?$/.exec(words);
  if (!match) return null;
  if (match[2]) return match[1] === "start" ? "new" : null;
  return match[1] as RecordingCommand;
}

// Only remove a distinct final command sentence from the editable draft.
// Never truncate audio or rewrite the evidence on a timing estimate.
export function withoutStopCommand(text: string) {
  const tail = /[.!?।]\s+([^.!?।]+[.!?]?)\s*$/.exec(text);
  return tail && recordingCommand(tail[1]) === "stop" ? text.slice(0, tail.index + 1) : text;
}

type Recognition = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  processLocally?: boolean;
  onstart: () => void;
  onresult: (event: { resultIndex: number; results: SpeechRecognitionResultList }) => void;
  onerror: (event: { error: string }) => void;
  onend: () => void;
  start(): void;
  abort(): void;
};
type Options = { langs: string[]; processLocally: boolean };
type Engine = {
  new(): Recognition;
  available?(options: Options): Promise<string>;
  install?(options: Options): Promise<boolean>;
};
export const english = { langs: ["en-US"], processLocally: true };
export function speechEngine() {
  const browser = window as Window & { SpeechRecognition?: Engine; webkitSpeechRecognition?: Engine };
  return browser.SpeechRecognition ?? browser.webkitSpeechRecognition;
}

export function listenForCommands(
  Engine: Engine,
  local: boolean,
  ready: (listening: boolean) => void,
  command: (value: RecordingCommand) => void,
  fail: (message: string) => void,
) {
  let current: Recognition | undefined;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let shortSessions = 0;
  let closed = false;
  function close() {
    closed = true;
    clearTimeout(timer);
    const previous = current;
    current = undefined;
    previous?.abort();
  }
  function error(reason: string) {
    close();
    fail(reason);
  }
  function start() {
    if (closed) return;
    try {
      const engine = new Engine();
      current = engine;
      engine.lang = english.langs[0];
      engine.continuous = true;
      engine.interimResults = false;
      if (local) {
        if (!("processLocally" in engine)) return error("On-device commands are unavailable in this browser.");
        engine.processLocally = true;
        if (!engine.processLocally) return error("Could not enable on-device commands.");
      }
      const started = performance.now();
      let next = 0;
      engine.onstart = () => { if (current === engine) ready(true); };
      engine.onresult = event => {
        if (current !== engine || document.hidden) return;
        for (let i = Math.max(next, event.resultIndex); i < event.results.length; i++) {
          const result = event.results[i];
          if (!result.isFinal) continue;
          next = i + 1;
          const value = recordingCommand(result[0]?.transcript ?? "");
          if (value) {
            next = event.results.length;
            command(value);
            return;
          }
        }
      };
      engine.onerror = event => {
        if (current !== engine || event.error === "no-speech") return;
        error(event.error === "not-allowed" || event.error === "service-not-allowed"
          ? "Microphone or speech access denied. Check browser permissions."
          : "Voice commands stopped. Use the recording buttons or try again.");
      };
      engine.onend = () => {
        if (current !== engine) return;
        current = undefined;
        ready(false);
        shortSessions = performance.now() - started < 1500 ? shortSessions + 1 : 0;
        if (shortSessions >= 3) return error("Voice commands could not stay connected. Use the recording buttons.");
        timer = setTimeout(start, 300);
      };
      engine.start();
    } catch {
      error("Voice commands could not start. Check your microphone and browser support.");
    }
  }
  start();
  return close;
}
