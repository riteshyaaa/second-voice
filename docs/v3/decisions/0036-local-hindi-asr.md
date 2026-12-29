# 0036 · Optional local Hindi recognition

Accepted for engineering evaluation on 2026-12-30.

The workshop pairs Hindi (`hi`) with Telegram TinyASR when configured. English, automatic detection, Hinglish and English voice commands retain Whisper. Explicit API requests for Whisper stay reproducible. Cloud selections and the optional Meta versus Whisper check stay independent.

Use the [upstream WebAssembly file API](https://github.com/dkaraush/tinyasr/tree/c2e03f26442ab2e4b9e14c3919a85eede2f86d84/web) in a local Node subprocess with pinned, checksum-verified weights and Silero VAD. The [model card](https://huggingface.co/TelegramMessenger/TinyASR) and [runtime license](https://github.com/dkaraush/tinyasr/blob/c2e03f26442ab2e4b9e14c3919a85eede2f86d84/LICENSE) identify Apache 2.0. Assets remain outside Git.

The worker receives normalized PCM through stdin and emits words and times. Separate workers isolate each request and allow cancellation at the cost of repeated model loading. Preview windows use repeated batch recognition. No persistent native streaming session, vocabulary prompting or calibrated confidence is claimed. The local server receives microphone audio even when no cloud service is selected. Storage and speech confirmation policies remain unchanged.

Synthetic checks establish wiring only. Compare both engines on the same consented Hindi recordings with speaker-confirmed intent before making accuracy claims. Disable the pack by clearing LOCAL_TINYASR_DIR in the launcher environment or moving the installed directory out of models/tinyasr before startup.
