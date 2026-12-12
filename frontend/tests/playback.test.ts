import { it, expect, vi, afterEach } from "vitest";
import { localVoices, playSpeech, stopSpeech } from "../lib/playback";

const reply = { confirmed_text: "Do not take 15 mg.", confirmed_language: "en", fallback: true, audio_url: "" };
function browser() {
  const speak = vi.fn();
  const cancel = vi.fn();
  vi.stubGlobal("SpeechSynthesisUtterance", class { constructor(public text: string) {} });
  vi.stubGlobal("window", {speechSynthesis: {
    speak, cancel, getVoices: () => [
      {lang:"en-IN", name:"Online", localService:false},
      {lang:"en-US", name:"Local", localService:true},
      {lang:"hi-IN", name:"Unknown"},
    ],
  }});
  return {speak, cancel};
}
afterEach(() => { stopSpeech(); vi.unstubAllGlobals(); });

it("selects only matching local voices and applies controls", async () => {
  const {speak} = browser();
  expect(localVoices("hi")).toEqual([]);
  expect(localVoices("mr")).toEqual([]);
  await playSpeech(async () => reply, vi.fn(), {rate:1.2, volume:0.5, pitch:0.8});
  expect(speak.mock.calls[0][0]).toMatchObject({text:reply.confirmed_text, rate:1.2,
    pitch:0.8, volume:0.5, voice:{name:"Local"}});
});

it("never starts stale loads or resurrects cancelled callbacks", async () => {
  const {speak, cancel} = browser();
  const report = vi.fn();
  let resolve!: (value: typeof reply) => void;
  const late = playSpeech(() => new Promise<typeof reply>(r => {resolve = r;}), report);
  await playSpeech(async () => reply, report);
  resolve(reply);
  await late;
  expect(speak).toHaveBeenCalledTimes(1);
  stopSpeech();
  expect(cancel).toHaveBeenCalledTimes(1);
  speak.mock.calls[0][0].onstart();
  expect(report).toHaveBeenLastCalledWith("Cancelled", undefined);
});

it("blocks remote, missing or unexpected voice paths", async () => {
  const {speak} = browser();
  const report = vi.fn();
  for (const options of [{voice:"Online"}, {cloud:true}, {voice:"missing"}]) {
    await playSpeech(async () => reply, report, options);
    expect(report).toHaveBeenLastCalledWith("Failed", expect.any(String));
  }
  expect(speak).not.toHaveBeenCalled();
});
