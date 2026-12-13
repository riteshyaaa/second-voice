import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { LiveRecorder } from "../lib/streaming";
const ticket = vi.hoisted(() => vi.fn(async () => ({ticket:"test"})));

vi.mock("../lib/api", () => ({
  API_URL: "http://localhost:18000", api: { streamTicket: ticket },
}));

class Socket {
  static OPEN = 1;
  readyState = 1;
  bufferedAmount = 0;
  sent: string[] = [];
  onmessage = (_e: {data: string}) => {};
  onclose = () => {};
  constructor() { sockets.push(this); }
  send(raw: string) { this.sent.push(JSON.parse(raw).type); }
  close() { this.readyState = 3; this.onclose(); }
  emit(type: string, event_seq: number, generation = "live") {
    this.onmessage({data: JSON.stringify({v:1, session_id:"test", generation, type, event_seq})});
  }
}
const sockets: Socket[] = [];
const stop = vi.fn();
const track = {stop, onended: null as null | (() => void)};
const media = {getTracks: () => [track], getAudioTracks: () => [track]};
const port = {onmessage: (_e: {data: Float32Array}) => {}};
const mic = vi.fn(async () => media);
const node = {connect: vi.fn((target: unknown) => target), disconnect: vi.fn()};

beforeEach(() => {
  sockets.length = 0;
  vi.stubGlobal("WebSocket", Socket);
  vi.stubGlobal("navigator", {mediaDevices: {getUserMedia: mic}});
  vi.stubGlobal("AudioContext", class {
    sampleRate = 16000;
    audioWorklet = {addModule: async () => {}};
    createMediaStreamSource() { return node; }
    createGain() { return {...node, gain: {value: 1}}; }
    async close() {}
  });
  vi.stubGlobal("AudioWorkletNode", class {
    port = port;
    connect = node.connect;
    disconnect = node.disconnect;
  });
});
afterEach(() => { vi.unstubAllGlobals(); vi.clearAllMocks(); });

async function start(rec: LiveRecorder) {
  const ready = rec.start(1, "en", 4, false);
  await Promise.resolve();
  const socket = sockets[sockets.length-1];
  socket.emit("session_ready", 1);
  await ready;
  return socket;
}

it("binds once, ignores stale and early results, and only accepts a final after stop", async () => {
  const r = new LiveRecorder();
  const events: string[] = [];
  r.onEvent = e => events.push(e.type);
  const ws = await start(r);
  ws.emit("session_ready", 2, "old");
  ws.emit("final_transcript", 99, "old");
  ws.emit("final_transcript", 99);
  ws.emit("provisional_transcript", 2);
  ws.emit("provisional_transcript", 2);
  port.onmessage({data: new Float32Array(8100)});
  r.pause();
  port.onmessage({data: new Float32Array(8000)});
  r.resume();
  r.finalize();
  ws.emit("provisional_transcript", 3);
  ws.emit("final_transcript", 4);
  ws.emit("final_transcript", 5);
  expect(events).toEqual(["provisional_transcript", "final_transcript"]);
  expect(ws.sent).toEqual(["start","audio_chunk","audio_chunk","pause","resume","finalize"]);
  expect(r.state).toBe("REVIEW_REQUIRED");
  expect(stop).toHaveBeenCalledOnce();
});

it("releases permission granted after cancellation without sending audio", async () => {
  let allow!: (m: typeof media) => void;
  mic.mockImplementationOnce(() => new Promise(resolve => { allow = resolve; }));
  const r = new LiveRecorder();
  const pending = start(r);
  await vi.waitFor(() => expect(mic).toHaveBeenCalledOnce());
  r.cancel();
  allow(media);
  expect((await pending).sent).toEqual(["cancel"]);
  expect(stop).toHaveBeenCalledOnce();
  expect(r.state).toBe("CANCELLED");
});

it("fails closed on a full socket during final flush", async () => {
  const r = new LiveRecorder();
  const ws = await start(r);
  port.onmessage({data:new Float32Array(80)});
  ws.bufferedAmount = 256001;
  r.finalize();
  expect(r.state).toBe("FAILED");
  expect(ws.sent).toEqual(["start"]);
  expect(stop).toHaveBeenCalledOnce();
});

it("interrupts on microphone loss and requires a fresh ticket without replay", async () => {
  const r = new LiveRecorder();
  const failure = vi.fn();
  r.onFailure = failure;
  const old = await start(r);
  track.onended!();
  old.emit("final_transcript", 2);
  expect(failure).toHaveBeenCalledOnce();
  expect(r.state).toBe("FAILED");
  const next = new LiveRecorder();
  const ws = await start(next);
  expect(ticket).toHaveBeenCalledTimes(2);
  expect(ws.sent).toEqual(["start"]);
  ws.close();
  expect(next.state).toBe("FAILED");
  expect(stop).toHaveBeenCalledTimes(2);
});

it("does not open a microphone for malformed handshakes or after a connection timeout", async () => {
  vi.useFakeTimers();
  const r = new LiveRecorder();
  try {
    const pending = r.start(1, "en", 4, false);
    await Promise.resolve();
    const ws = sockets[0];
    ws.onmessage({data:"{"});
    ws.emit("session_ready", 0);
    ws.emit("session_ready", 1, "");
    const rejected = expect(pending).rejects.toThrow("timed out");
    await vi.advanceTimersByTimeAsync(10001);
    await rejected;
    r.cancel();
    ws.emit("session_ready", 1);
    expect(mic).not.toHaveBeenCalled();
  } finally { vi.useRealTimers(); }
});

it("does not restart paused capture on a late ack or continue after a terminal error", async () => {
  const r = new LiveRecorder();
  const ws = await start(r);
  r.pause();
  ws.onmessage({data: JSON.stringify({v:1, session_id:"test", generation:"live",
    type:"processing_state", state:"RECORDING", event_seq:2})});
  expect(r.state).toBe("PAUSED");
  ws.emit("terminal_error", 3);
  expect(r.state).toBe("FAILED");
  expect(stop).toHaveBeenCalledOnce();
  expect(ws.readyState).toBe(3);
});

it("closes the socket on permission denial and cannot stream buffered audio", async () => {
  mic.mockRejectedValueOnce(new Error("denied"));
  const r = new LiveRecorder();
  await expect(start(r)).rejects.toThrow("denied");
  expect(sockets[0].readyState).toBe(3);
  expect(sockets[0].sent).toEqual([]);
});
