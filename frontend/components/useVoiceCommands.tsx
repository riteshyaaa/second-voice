"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { english, listenForCommands, speechEngine, type RecordingCommand } from "@/lib/voiceCommands";
import { listenLocally, localCommandHost } from "@/lib/localCommands";

type Options = {
  localAvailable: boolean;
  visible: boolean;
  capturing: boolean;
  busy: boolean;
  run: (command: RecordingCommand) => string;
};

// Owned by the persistent workshop. Changing the timer or draft must not
// restart recognition, and a late result must never act on an old recording.
type Mode = "device" | "browser" | "whisper";

export default function useVoiceCommands({ visible, capturing, busy, run, localAvailable }: Options) {
  const [expanded, setExpanded] = useState(false);
  const [mode, setMode] = useState<Mode | null>(null);
  const [pack, setPack] = useState<"checking" | "available" | "download" | "installing" | "missing">("checking");
  const [listening, setListening] = useState(false);
  const [checking, setChecking] = useState(false);
  const revision = useRef(0);
  useLayoutEffect(() => { revision.current++; }, [capturing]);
  const [replaying, setReplaying] = useState(false);
  const [message, setMessage] = useState("");
  const packRequest = useRef(0);
  const action = useRef(run);
  useLayoutEffect(() => { action.current = run; });

  useEffect(() => {
    if (!expanded || mode) return;
    let valid = true;
    const Engine = speechEngine();
    if (!Engine?.available) {
      setPack("missing");
      return;
    }
    setPack("checking");
    Engine.available(english).then(status => {
      if (valid) setPack(status === "available" ? "available"
        : Engine.install && ["downloadable", "downloading"].includes(status) ? "download" : "missing");
    }).catch(() => { if (valid) setPack("missing"); });
    return () => { valid = false; packRequest.current++; };
  }, [expanded, mode]);

  async function install() {
    const id = ++packRequest.current;
    setMessage("");
    setPack("installing");
    const timeout = setTimeout(() => {
      if (id === packRequest.current) {
        setPack("download");
        setMessage("The speech pack is taking longer than expected. Reopen Voice commands to check availability.");
      }
    }, 60000);
    try {
      const installed = await speechEngine()?.install?.(english);
      if (id !== packRequest.current) return;
      setPack(installed ? "available" : "download");
      setMessage(installed ? "" : "English speech pack was not installed.");
    } catch {
      if (id !== packRequest.current) return;
      setPack("download");
      setMessage("Could not install the English speech pack.");
    } finally {
      clearTimeout(timeout);
    }
  }

  const allowedHere = visible || capturing;
  useEffect(() => {
    if (!allowedHere) {
      setMode(null);
      setMessage("");
      setExpanded(false);
    }
  }, [allowedHere]);

  useEffect(() => {
    if (!mode) return;
    function hide() {
      if (document.hidden) {
        setMode(null);
        setMessage("Voice commands turned off when you left this tab.");
      }
    }
    function playback() {
      setReplaying(Array.from(document.querySelectorAll("audio")).some(audio => !audio.paused));
    }
    hide();
    playback();
    document.addEventListener("visibilitychange", hide);
    document.addEventListener("play", playback, true);
    document.addEventListener("pause", playback, true);
    return () => {
      document.removeEventListener("visibilitychange", hide);
      document.removeEventListener("play", playback, true);
      document.removeEventListener("pause", playback, true);
    };
  }, [mode, visible, capturing]);

  const suspended = busy || replaying;
  const browserCapture = mode !== "whisper" && capturing;
  useLayoutEffect(() => {
    setListening(false);
    setChecking(false);
    if (!mode || !allowedHere || suspended || document.hidden) return;
    const dispatch = (value: RecordingCommand) => setMessage(action.current(value));
    const fail = (reason: string) => { setMode(null); setMessage(reason); setExpanded(true); };
    if (mode === "whisper") return listenLocally(setListening, dispatch, () => revision.current, setChecking, fail);
    const Engine = speechEngine();
    if (!Engine) {
      setMode(null);
      setMessage("Voice commands are unavailable in this browser.");
      return;
    }
    return listenForCommands(Engine, mode === "device", setListening, dispatch, fail);
  }, [mode, allowedHere, suspended, browserCapture]);

  function enable(value: Mode) {
    setMode(value);
    setMessage("");
    setExpanded(false);
  }
  if (!visible && !mode) return null;
  if (mode) return (
    <div className="voice-commands">
      <strong role="status">{suspended ? "Voice commands paused" : listening
        ? mode === "device" ? "Listening on device" : mode === "whisper" ? "Listening with local Whisper" : "Listening with browser service"
        : "Starting voice commands…"}</strong>
      <button onClick={() => { setMode(null); setMessage(""); }}>Turn off voice commands</button>
      {checking && <p role="status">Checking command…{!capturing && " Wait for recording to start before speaking your message."}</p>}
      {!suspended && !checking && <p>{capturing ? "Pause briefly, then say “Stop recording” or “Cancel recording”."
        : "Say “Start recording” or “Start a new recording”."}</p>}
      {message && <p role="status">{message}</p>}
    </div>
  );
  return (
    <div className="voice-commands">
      <button aria-expanded={expanded} onClick={() => { setExpanded(!expanded); setMessage(""); }}>
        Voice commands
      </button>
      {expanded && (
        <div className="stack">
          <p>Say each command on its own in English. “Start recording” begins a recording.
            “Stop recording” sends it for review. “Cancel recording” discards it.
            “Start a new recording” replaces the current draft.</p>
          <p>The microphone listens between recordings until you turn commands off or leave this tab.
            A spoken stop can be heard in the recording. Check the draft before confirming.</p>
          {localAvailable && localCommandHost() && <>
            <p>Local Whisper checks short phrases on this computer without saving them. Pause for a second after each command.</p>
            <button className="action" onClick={() => enable("whisper")}>Listen with local Whisper</button>
          </>}
          {!speechEngine() ? <p>Browser speech recognition unavailable.</p> : <>
          {pack === "available" ? <button className="action" onClick={() => enable("device")}>Listen on this device</button>
            : pack === "missing" ? <p>On-device English recognition unavailable.</p>
            : <button disabled={pack !== "download"} onClick={install}>
              {pack === "checking" ? "Checking device…" : pack === "download" ? "Download English speech pack" : "Installing…"}
            </button>}
          <p>Your browser’s speech service may send everything the microphone hears, including your message,
            to its provider. This permission is separate from Meta and applies until you turn off voice commands.</p>
          <button onClick={() => enable("browser")}>Allow browser speech service and listen</button>
          </>}
        </div>
      )}
      {message && <p role="status">{message}</p>}
    </div>
  );
}
