// One isolated, offline file session. Input is mono PCM16LE at 16 kHz.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { gunzipSync } from "node:zlib";
import { createHash } from "node:crypto";

const dir = process.argv[2];
const manifest = JSON.parse(readFileSync(new URL("./tinyasr.json", import.meta.url)));
function artifact(name) {
  const bytes = readFileSync(join(dir, name));
  if (createHash("sha256").update(bytes).digest("hex") !== manifest.files[name])
    throw new Error("Incorrect TinyASR artifact");
  return name.endsWith(".gz") ? gunzipSync(bytes) : bytes;
}

const { instance } = await WebAssembly.instantiate(artifact("tinyasr.wasm"), {
  env: { now: () => performance.now() / 1000 },
});
const x = instance.exports;
function copy(bytes) {
  const ptr = x.tinyasr_alloc(bytes.length);
  new Uint8Array(x.memory.buffer, ptr, bytes.length).set(bytes);
  return [ptr, bytes.length];
}
const err = x.tinyasr_alloc(512);
const pack = copy(artifact("hi-mr-ur.tzf.gz"));
const vad = copy(artifact("silero_vad.onnx.gz"));
const model = x.tinyasr_load(...pack, ...vad, err, 512);
if (!model) throw new Error("Model load failed");
x.tinyasr_dealloc(...pack);
x.tinyasr_dealloc(...vad);
const [lang] = copy(Buffer.from("hi\0"));
const file = x.tinyasr_file_new(model, lang, 4, err, 512);
if (!file) throw new Error("File session failed");
const words = [];
function drain() {
  for (let ptr; (ptr = x.tinyasr_file_next(file));) {
    const memory = Buffer.from(x.memory.buffer);
    const end = memory.indexOf(0, ptr);
    if (end < ptr || end - ptr > 524288) throw new Error("Invalid result");
    for (const word of JSON.parse(memory.toString("utf8", ptr, end))) {
      if (typeof word.text !== "string" || words.length >= 5000)
        throw new Error("Invalid word");
      words.push(word);
    }
  }
}
const pcm = readFileSync(0);
const ptr = x.tinyasr_alloc(80000 * 4);
for (let offset = 0; offset < pcm.length; offset += 160000) {
  const size = Math.min(80000, (pcm.length - offset) / 2);
  const samples = new Float32Array(x.memory.buffer, ptr, size);
  for (let i = 0; i < size; i++) samples[i] = pcm.readInt16LE(offset + i * 2) / 32768;
  x.tinyasr_file_push(file, ptr, size);
  drain();
}
x.tinyasr_file_finish(file);
drain();
x.tinyasr_file_free(file);
process.stdout.write(JSON.stringify(words));
