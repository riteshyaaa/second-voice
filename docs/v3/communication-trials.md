# Everyday communication trials

2026-12-29 · Engineering rehearsal only. **No participant data collected.** [19B is blocked](phase19b-checklist.md). This page and the command do not authorize recruitment, recording, external transfer or training. Use the [governance plan](phase19-governance.md) and [meaning protocol](phase19-meaning.md) before any participant work.

## Scenario bank for review

These examples are prompts for protocol review. The speaker chooses the intended wording, including script and language switches. Never copy a prompt into a reference without verification.

| Situation | English | Hindi | Hinglish |
| --- | --- | --- | --- |
| Ask for time | Give me a minute. | मुझे एक मिनट दीजिए। | मुझे one minute दीजिए। |
| Correct a drink order | No sugar. | चीनी नहीं। | Sugar नहीं। |
| Ask for a call | Please call Aarav. | आरव को फ़ोन कर दो। | Aarav को call कर दो। |
| Change a plan | Tomorrow, not today. | आज नहीं, कल। | Today नहीं, कल। |
| Request assistance | Move the chair closer. | कुर्सी पास कर दो। | Chair पास कर दो। |
| Decline assistance | I can do it myself. | मैं खुद कर सकता हूँ। | मैं खुद कर लूँगा, thanks. |

Plan spontaneous as well as prompted messages. Include varied speech patterns, pauses and recording conditions, with participant-selected breaks. Balance tasks across languages and correction methods. Freeze training, development and held-out partitions before inspecting results. Never infer a diagnosis or consent from audio. Record a separate independent acoustic transcription and the speaker's own confirmed intended words, using accessible non-speech confirmation where preferred.

## Private input contract

Keep the original audio, the [Phase 3 manifest](dataset-registry.md) named `manifest.jsonl`, and consent records under a protected root outside the repository. Use an approved registry entry with evaluation rights. The current registry has **no participant dataset approved for this comparison**. Do not relabel recordings as synthetic. Keep one consistent pseudonymous speaker ID across all partitions. Include all splits together for speaker, source and recording leakage checks. The runner accepts 1–100 rows per complete manifest, languages `en`, `hi`, `hinglish`, and scores only `test`. Use the independently transcribed words for `reference_transcript`.

For each row, `permissions/<audio_sha256>.json` links the recording to the speaker-confirmed intention and the approved consent ledger. The following denied example cannot enable processing. The coordinator maintains these records from verified, revocable grants. The tool checks flags and dates, but cannot authenticate the person or the approval.

```json
{
  "speaker_id": "example",
  "audio_sha256": "0000000000000000000000000000000000000000000000000000000000000000",
  "approval_ref": "DENIED-EXAMPLE",
  "intended_words": "No sugar.",
  "speaker_confirmed": false,
  "store": false,
  "evaluate": false,
  "meta_audio": false,
  "revoked": true,
  "granted_at": "2026-01-01T00:00:00Z",
  "expires_at": "2026-01-02T00:00:00Z"
}
```

On withdrawal mark the corresponding permissions revoked immediately, stop active tasks and follow the approved deletion procedure for originals, annotations, permissions, derived files, provider copies and backups. The runner reads existing private files. It does not manage retention, recall an already sent request or alter the source files.

From the backend directory in the ASR environment run `python -m scripts.communication_trials <private-root>` for local validation. Only after independent authorization, `--compare` additionally requires registry third-party rights and explicit Meta audio permission per test clip. It reads the project Meta settings and the installed Whisper checkpoint. `--rate` displays private readings in random order without provider names on an interactive terminal. Only use an approved private terminal without logging. The command returns aggregate JSON, which can still contain sensitive small groups. Keep it private. A provider failure returns exit 1 with attempted denominators. Invalid inputs stop the run with exit 2.

## What is measured

- Both recognizers receive the same bytes and level adjustment policy, without references or personal vocabulary. Each runs once per clip. The selective arm reuses those exact outputs, retaining nonempty Meta text, flagging disagreements on results of at most two words and using a nonempty Whisper reading after an empty or failed Meta result. This is a routing simulation. The workshop reports explicit Meta failures to the user.
- Micro WER and CER use Phase 3 normalization. Empty successes incur deletions. Failures are excluded from text scoring and counted separately. Paired WER uses the intersection of scoreable attempts. No reference-based model selection. No routing latency claim.
- Rate meaning against the intended wording as `preserved`, `changed`, `uncertain` or leave blank. The rate is changed divided by changed plus preserved. Uncertain and missing are separate. Use independent adjudication for a study. The CLI accepts one final label per arm and message.
- In the workshop, expand **Review time and edits** after confirmation. Word changes use token edit distance from the first suggestion, including case changes and excluding punctuation. Review time begins at the first draft. Start-to-confirmation begins at batch or live recording, retry, or Understand for typed input. Neither measures actual listener delivery. For an observed task, separately time the start of the exchange to successful communication. Enter e.g. `preserved word 9100 1 2100` for label, editing method, observed communication time in ms, word changes and review time in ms. Only include times for the actual corresponding attempt. Mode can be `word`, `sentence`, `mixed` or `none`. No telemetry is uploaded by the workshop.
- Compare median times and corrections by mode descriptively. For a speed claim use randomized counterbalanced matched tasks within each speaker, usual-method controls, abandonment and listener success, and the [statistical plan](phase19-statistics.md). Do not treat repeated arm outputs as independent observations.
- No training permission is accepted here. Speaker-specific training remains a separate Phase 5C decision requiring its own consent, enough independent sessions, independent validation and a protected final test. Never tune on these test results.

## Rehearsal evidence

Four newly synthesized English Windows speech clips, 14 normalized words, used the installed CPU Whisper model and live Meta transcription. Both returned four scoreable readings, each with zero normalized word errors. The selective simulation triggered twice, with no disagreement. No participant, Hindi or Hinglish acoustic result, meaning rating or measured speed benefit follows from this tiny wiring check. No training was run.
