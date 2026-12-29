import { api, API_URL } from "./api";
import { encodeWavPCM, TARGET_RATE } from "./audio";
import type { RecordingCommand } from "./voiceCommands";

export function localCommandHost() {
  const loopback = ["localhost", "127.0.0.1", "[::1]"];
  return loopback.includes(location.hostname) && loopback.includes(new URL(API_URL, location.href).hostname);
}

// Keep a short lead-in so a quiet first syllable survives the activity gate.
// Skip long utterances as a whole rather than interpreting a fragment as a command.
export function phraseDetector(submit: (pcm: Blob) => void) {
  const lead = TARGET_RATE / 4;
  const buffer = new Float32Array(TARGET_RATE * 6);
  let size = 0, quiet = 0, voiced = 0;
  return (samples: Float32Array) => {
    let energy = 0;
    for (const value of samples) energy += value * value;
    const speech = energy > samples.length * 0.009 ** 2;
    if (!speech && !voiced && size + samples.length > lead) {
      const drop = size + samples.length - lead;
      buffer.copyWithin(0, drop, size);
      size -= drop;
    }
    if (size + samples.length <= buffer.length) buffer.set(samples, size);
    size = Math.min(buffer.length + 1, size + samples.length);
    if (speech) {
      voiced += samples.length;
      quiet = 0;
    } else if (voiced && (quiet += samples.length) >= TARGET_RATE * 0.8) {
      if (voiced >= TARGET_RATE * 0.18 && size <= buffer.length) {
        const wav = encodeWavPCM(buffer.subarray(0, size));
        submit(wav.slice(44, wav.size, "application/octet-stream"));
      }
      size = quiet = voiced = 0;
    }
  };
}

export function listenLocally(ready: (listening: boolean) => void,
                              command: (value: RecordingCommand) => void,
                              revision: () => number,
                              checking: (active: boolean) => void,
                              fail: (message: string) => void) {
  let stream: MediaStream | undefined;
  let context: AudioContext | undefined;
  let processor: AudioWorkletNode | undefined;
  const controller = new AbortController();
  const { signal } = controller;
  function close() {
    controller.abort();
    if (processor) processor.port.onmessage = null;
    stream?.getTracks().forEach(track => track.stop());
    if (context && context.state !== "closed") void context.close();
  }
  function error() {
    if (signal.aborted) return;
    close();
    fail("Local commands stopped. Check the microphone and local speech tools, or use the buttons.");
  }
  let running = false;
  let queued: {pcm: Blob; version: number} | undefined;
  async function submit(pcm: Blob, version = revision(), cancelAfterStart = false) {
    if (signal.aborted) return;
    if (running) { queued = {pcm, version}; return; }
    let started = false;
    running = true;
    checking(true);
    try {
      const result = await api.commandAudio(pcm, signal);
      if (signal.aborted) return;
      const value = result.command;
      // A result from before a manual transition must not control the next
      // take. Only a cancel queued behind a voice start can cross that boundary.
      const delta = revision() - version;
      if (delta && !(cancelAfterStart && delta === 1 && value === "cancel")) return;
      if (value === "start" || value === "new" || value === "stop" || value === "cancel") {
        if (!document.hidden) {
          started = value === "start" || value === "new";
          command(value);
        }
      }
    } catch { error(); }
    finally {
      running = false;
      const next = queued;
      queued = undefined;
      if (next) void submit(next.pcm, next.version, started && next.version === version);
      else if (!signal.aborted) checking(false);
    }
  }
  async function start() {
    if (!localCommandHost()) return error();
    context = new AudioContext({sampleRate: TARGET_RATE});
    await context.resume();
    if (signal.aborted) return;
    await context.audioWorklet.addModule("/stream-processor.js");
    if (signal.aborted) return;
    stream = await navigator.mediaDevices.getUserMedia({audio:true});
    if (signal.aborted) { stream.getTracks().forEach(track => track.stop()); return; }
    stream.getTracks().forEach(track => { track.onended = error; });
    processor = new AudioWorkletNode(context, "secondvoice-stream");
    const ingest = phraseDetector(submit);
    processor.port.onmessage = event => ingest(event.data);
    processor.onprocessorerror = error;
    context.createMediaStreamSource(stream).connect(processor);
    const silent = context.createGain();
    silent.gain.value = 0;
    processor.connect(silent).connect(context.destination);
    ready(true);
  }
  void start().catch(error);
  return close;
}
