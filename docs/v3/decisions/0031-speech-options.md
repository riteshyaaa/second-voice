# 0031 · Independent recognition and suggestion choices

Accepted for Gate A engineering, 2026-12-28. See [0030](0030-local-voice-review.md).

## Decision

Keep the original recording as evidence only under the existing storage permission and retention window. Without storage permission, replay is unavailable. Normalize a separate copy for recognition. The optional fixed gain stage targets about −22 dBFS RMS, caps gain at 9 dB and leaves peak headroom. It skips near silence, loud audio and clips without headroom. It preserves pauses. A louder room sound may also become more noticeable. This stage cannot recover missing phonemes or separate background voices. Store processing metadata with transcript evidence. Never overwrite the source or retain an enhanced recording.

Choose one recognizer per final request. The workshop prefers local CPU Whisper. Other choices are Meta, OpenAI and Sarvam. Live previews stay local when available. Choose local rules, Meta, OpenAI or Anthropic Claude separately for text. An explicit selection disables provider substitution. Keep older omitted-provider behavior for existing callers. A configured model has not necessarily passed a live request.

Audio and text cloud permission apply independently to one request. Sharing personal context requires separate permission. Sending a transcript still reveals its words, including any names. A provider can have its own retention terms. Only explicit local Whisper requests can add up to five nearby spellings seen in at least two consistent approved corrections to the bounded keyword list. Recompute from current rows on each request. Removing a correction can remove the hint. Hints can bias recognition incorrectly. Review remains necessary.

Present only bounded, distinct suggestions that pass deterministic checks. Unsupported changes may be withheld. Users can edit, reject, replay when authorized or type instead. A draft never authorizes playback. This approach uses existing correction memory without fine-tuning on a speaker's recordings.

## Configuration and evidence

For a Windows workshop with both Meta models preselected, run `.venv-asr/Scripts/python.exe backend/scripts/local_voice.py --meta` from the repository root. This mode reads only META_API_KEY, META_ASR_MODEL and META_SPARK_MODEL from the root .env and pins the Meta API host. Restart after changing the key. The speaker still grants audio and text access separately per message. The health endpoint reports configuration without probing the remote service. Check the provider labels in the review for actual usage.

Run the normal Windows launcher with `.venv-asr/Scripts/python.exe backend/scripts/local_voice.py`. Add `--enable-cloud` only to allow backend credentials supplied through process environment variables. Never put provider secrets in public frontend variables. Keep keys unset for local use.

| Service | Backend variables |
| --- | --- |
| OpenAI | OPENAI_API_KEY, OPENAI_ASR_MODEL (default gpt-transcribe), OPENAI_TEXT_MODEL (set explicitly for suggestions) |
| Anthropic | ANTHROPIC_API_KEY and ANTHROPIC_MODEL |
| Sarvam | SARVAM_API_KEY, SARVAM_ASR_MODEL (default saaras:v4). Maximum 30 seconds |
| Meta | META_API_KEY and existing META_ASR_MODEL and META_SPARK_MODEL settings |

Provider contracts consulted for [OpenAI speech](https://developers.openai.com/api/reference/resources/audio/subresources/transcriptions/methods/create/), [Responses](https://developers.openai.com/api/reference/resources/responses/methods/create/), [Claude Messages](https://platform.claude.com/docs/en/api/messages/create) and [Sarvam transcription](https://docs.sarvam.ai/api-reference-docs/speech-to-text/transcribe). Use model IDs compatible with these endpoints. Test credentials, model access, language behavior and retention terms before a pilot.

No new model weights or database migration. Synthetic checks establish wiring only. Gate B still requires consented held-out target speakers, language and severity breakdowns, error rates, harmful substitutions, abstention and correction burden against a baseline. Gate C remains closed.
