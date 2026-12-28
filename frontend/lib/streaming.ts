import { API_URL, api } from "./api";

export type StreamEvent = { v: 1; type: string; session_id: string; generation: string;
  event_seq: number; [key: string]: unknown };
export type StreamStatus = "CONNECTING" | "RECORDING" | "PAUSED" | "FINALIZING" |
  "REVIEW_REQUIRED" | "CANCELLED" | "FAILED";

/** One request-only microphone session. Audio is never retained by this class. */
export class LiveRecorder {
  private ws: WebSocket | null = null;
  private stream: MediaStream | null = null;
  private context: AudioContext | null = null;
  private source: MediaStreamAudioSourceNode | null = null;
  private worklet: AudioWorkletNode | null = null;
  private heartbeat: ReturnType<typeof setInterval> | null = null;
  private session = "";
  private generation = "";
  private seq = 0;
  private eventSeq = 0;
  private frame: number[] = [];
  private resamplePhase = 0;
  private resampleSum = 0;
  private resampleCount = 0;
  private closed = false;
  state: StreamStatus = "CONNECTING";
  onEvent: (event: StreamEvent) => void = () => {};
  onFailure: (message: string) => void = () => {};

  async start(sessionId: number, language: string, pauseTolerance: number, allowExternal: boolean,
              asrProvider?: string, enhanceAudio = false) {
    if (this.closed || this.ws) return;
    const ticket = await api.streamTicket(sessionId) as { ticket: string };
    if (this.closed || this.ws) return;
    const url = new URL(API_URL);
    url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
    url.pathname = `/api/v1/audio/sessions/${sessionId}/stream`;
    const ws = new WebSocket(url.toString(), ["sv-stream-v1", `ticket.${ticket.ticket}`]);
    this.ws = ws;

    if (this.closed) { ws.close(); return; }
    await new Promise<void>((resolve, reject) => {
      const timeout = setTimeout(() => reject(new Error("Live connection timed out")), 10000);
      ws.onerror = ws.onclose = () => {
        clearTimeout(timeout);
        reject(new Error("Connection unavailable"));
      };
      ws.onmessage = (message) => {
        let event: StreamEvent;
        try { event = JSON.parse(message.data) as StreamEvent; } catch { return; }
        if (this.closed || !event || event.v !== 1 || !Number.isSafeInteger(event.event_seq) ||
            event.event_seq < 1 || typeof event.type !== "string") return;
        if (event.type === "session_ready") {
          if (this.session || typeof event.session_id !== "string" || !event.session_id ||
              typeof event.generation !== "string" || !event.generation) return;
          clearTimeout(timeout);
          this.session = event.session_id;
          this.generation = event.generation;
          this.eventSeq = event.event_seq;
          resolve();
          return;
        }
        if (!this.session || event.session_id !== this.session || event.generation !== this.generation ||
            event.event_seq <= this.eventSeq) return;
        if (event.type === "final_transcript" && this.state !== "FINALIZING") return;
        if (event.type === "provisional_transcript" &&
            this.state !== "RECORDING" && this.state !== "PAUSED") return;
        this.eventSeq = event.event_seq;
        // Late acknowledgments cannot resume paused or finalized capture.
        if (event.type === "processing_state" && event.state !== this.state) {
          if (event.state !== "REVIEW_REQUIRED") return;
          this.state = "REVIEW_REQUIRED";
        }
        this.onEvent(event);
        if (event.type === "final_transcript") { this.state = "REVIEW_REQUIRED"; this.closed = true; this.release(); ws.close(); }
        if (event.type === "terminal_error") this.fail(String(event.message || "Live recording failed."));
      };
    });
    if (this.closed) return;
    ws.onclose = () => { if (!this.closed) this.fail("Live connection lost."); };
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false } });
      if (this.closed) { this.release(); return; }
      this.context = new AudioContext();
      if (this.context.sampleRate < 16000 || this.context.sampleRate > 96000)
        throw new Error("This microphone sample rate is unsupported for live recording");
      await this.context.audioWorklet.addModule("/stream-processor.js");
      if (this.closed) { this.release(); return; }
      this.source = this.context.createMediaStreamSource(this.stream);
      this.worklet = new AudioWorkletNode(this.context, "secondvoice-stream");
      this.source.connect(this.worklet);
      // Keep the processor alive with a silent output. No microphone audio is played.
      const silent = this.context.createGain();
      silent.gain.value = 0;
      this.worklet.connect(silent).connect(this.context.destination);
      this.worklet.port.onmessage = ({ data }: MessageEvent<Float32Array>) => this.ingest(data);
      this.stream.getAudioTracks().forEach((track) => { track.onended = () => this.fail("Microphone disconnected. Restart live recording or use batch recording."); });
      this.send({ type: "start", format: "pcm_s16le", sample_rate: 16000, language,
        pause_tolerance_s: pauseTolerance, allow_external_processing: allowExternal,
        asr_provider: asrProvider, enhance_audio: enhanceAudio });
      this.state = "RECORDING";
      this.heartbeat = setInterval(() => this.send({ type: "ping" }), 10000);

    } catch (error) {
      this.release();
      ws.close();
      throw error;
    }
  }

  private send(fields: Record<string, unknown>) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN || this.closed) return;
    this.ws.send(JSON.stringify({ v: 1, session_id: this.session, generation: this.generation, ...fields }));
  }

  private ingest(input: Float32Array) {
    if (this.state !== "RECORDING" || !this.context || this.closed) return;
    const ratio = 16000 / this.context.sampleRate;
    for (let i = 0; i < input.length; i++) {
      this.resampleSum += input[i];
      this.resampleCount += 1;
      this.resamplePhase += ratio;
      if (this.resamplePhase >= 1) {
        const mean = this.resampleSum / this.resampleCount;
        this.frame.push(Math.max(-32768, Math.min(32767, Math.round(mean * 32767))));
        this.resamplePhase -= 1;
        this.resampleSum = 0;
        this.resampleCount = 0;
      }
    }
    while (!this.closed && this.frame.length >= 8000) this.flush(8000);
  }

  private flush(count = this.frame.length) {
    if (!count || !this.ws) return;
    if (this.ws.bufferedAmount > 256000) { this.fail("Live connection is overloaded. Restart or use batch recording."); return; }
    const samples = this.frame.splice(0, count);
    const bytes = new Uint8Array(samples.length * 2);
    const view = new DataView(bytes.buffer);
    samples.forEach((sample, i) => view.setInt16(i * 2, sample, true));
    let binary = "";
    for (const byte of bytes) binary += String.fromCharCode(byte);
    this.send({ type: "audio_chunk", seq: ++this.seq, data: btoa(binary) });
  }

  pause() {
    if (this.state !== "RECORDING") return;
    this.flush();
    if (this.closed) return;
    this.state = "PAUSED";
    this.send({ type: "pause" });
  }
  resume() {
    if (this.state !== "PAUSED") return;
    this.state = "RECORDING";
    this.send({ type: "resume" });
  }
  finalize() {
    if (this.state !== "RECORDING" && this.state !== "PAUSED") return;
    if (this.state === "RECORDING") this.flush();
    if (this.closed) return;
    this.state = "FINALIZING";
    this.release();
    this.send({ type: "finalize" });
  }
  cancel() {
    if (this.closed) return;
    this.send({ type: "cancel" });
    this.closed = true;
    this.state = "CANCELLED";
    this.release();
    this.ws?.close();
  }
  private fail(message: string) {
    if (this.closed) return;
    this.closed = true;
    this.state = "FAILED";
    this.release();
    this.ws?.close();
    this.onFailure(message);
  }
  private release() {
    if (this.heartbeat) clearInterval(this.heartbeat);
    this.heartbeat = null;
    this.worklet?.disconnect();
    this.source?.disconnect();
    this.worklet = null;
    this.source = null;
    this.context?.close().catch(() => {});
    this.context = null;
    this.stream?.getTracks().forEach((track) => { track.onended = null; track.stop(); });
    this.stream = null;
    this.frame = [];
  }
}
