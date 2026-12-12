# Language capability registry, 2026-12-06

`GET /api/v1/languages` exposes the ASR provider subset. `accepted_hints` are interface inputs, not supported-language outcomes. The database's `SUPPORTED_LANGUAGES` list also permits future metadata; it does not certify a language. `unknown` is a valid evidence state.

| Capability | Local Whisper, Hindi small CT2 | Meta ASR | Current TTS |
|---|---|---|---|
| Accepted ASR hints | `auto`, `en`, `hi`; Hinglish request maps to `auto` | `auto`, `en`, `hi` per current adapter contract | Not ASR |
| Automatic identification | Utterance language returned; 2/2 archived en/hi clips correctly labelled in Phase 8 probe | Adapter can omit hint and accept provider language; current live behavior unverified | None |
| Explicit hints | Implemented; same 2/2 archived outputs as auto in probe | Request field implemented; live multilingual behavior unverified | Explicit confirmed-message language |
| Multilingual recognition | En/hi typical speech exercised, 2 clips here and 10 prior; no target speaker | Unverified | En/hi voices curated in adapter, live output unverified |
| Code switching | Unverified; no mixed utterance corpus or segment language proof | Unverified | Mixed pronunciation unverified |
| Segment evidence | Word timestamps; no reliable per-word language labels | Unverified | None |
| Native streaming | No; bounded repeated batch windows only | No current native stream adapter | Not applicable |
| Transliteration | No ASR transliteration; separate exact local Hindi spelling preview only | None verified | None |
| Translation | No ASR translation; `task=transcribe` | No ASR translation claim | Separate Spark or exact local phrasebook request, never automatic |

Local model artifact SHA-256 `3fb5c3cf40b41940d9a8a75a90ff4659395580d7926181c8aa49d771e30695eb`; runtime and measurements: [Phase 8 results](phase8-results.md). The model card and provenance limits: [Phase 4 setup](phase4-local-asr.md). The Google/Azure/browser voice lists are configured choices, not verified pronunciation. Unknown or unsupported speech language returns a transparent unavailable voice result. Other Indian language codes remain metadata only; no full support is advertised.

## Phase 9 · 2026-12-12

See the [speech matrix](tts-capabilities.md) for the installed English inventory, missing Hindi voice and cloud candidate distinctions. The authenticated browser checked Roman preview without modifying Hindi text, including final danda punctuation. General transliteration and Hinglish pronunciation remain unverified.
