# Product vision

Second Voice helps people with dysarthria, atypical speech, or speech intelligibility difficulties communicate their own intended words. It is assistive communication, not diagnosis or treatment. The product must remain useful when ASR or cloud AI fails.

## Core journeys

1. Speak, inspect original audio and imperfect transcript, review evidence-based candidates, clarify or edit, confirm, then speak or display the final words.
2. Type a message or use a communication board without needing speech recognition.
3. Add and review personal vocabulary; optionally calibrate speech with explicit, revocable consent; compare any adaptation against a held-out baseline before activation.
4. Select language and voice, stop playback, control history/retention, export and delete personal data.
5. Use previously configured basic communication offline and optionally share only confirmed messages with a revocable conversation partner.

## Requirements

- **Functional:** accurate and provenance-labelled ASR, uncertainty and clarification, meaning-preserving reconstruction, confirmation-gated TTS, multilingual English/Hindi/Hinglish, personalization, boards, history, privacy controls, and graceful fallbacks. Streaming, acoustic adaptation, offline operation, partner mode, and model lifecycle are planned v3 capabilities, not current claims.
- **Quality:** measurable accuracy, latency, availability, cost, resource use, security, privacy, scalability, maintainability, and recovery. The initial targets in `acceptance-criteria.md` are hypotheses to measure, not promises.
- **Accessibility:** large and clear controls; keyboard, switch, screen-reader and touch access; WCAG 2.2 AA target; adjustable timing, text, contrast and motion; microphone-free route; no color-only status.
- **Limits:** no clinical claims without validation; no automatic speaking of AI text; no training without consent; no unsupported language or model capability claims. Typical-speech benchmarks do not establish atypical-speech usefulness.

Long term: evidence-backed personalized speech recognition and independent communication across unreliable networks and provider outages, validated with consenting intended users and communication professionals.
