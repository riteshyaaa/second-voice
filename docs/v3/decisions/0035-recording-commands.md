# 0035 - Opt-in recording commands

Accepted 2026-12-29

Speakers can control capture without reaching for the recorder. Communicate uses the browser SpeechRecognition interface when supported. The user chooses on-device English recognition or explicitly allows the browser service, which may process all microphone audio remotely. The on-device path requires processLocally support and an English speech pack. A failed request never switches services automatically. Command recognition does not use the app's transcription endpoint or persist its results.

On loopback, a separate option runs the installed Whisper model. The browser reuses the live PCM worklet and isolates short phrases by activity and silence. It keeps one request in flight and one waiting clip. Authenticated POST `/api/v1/speech/command` accepts up to six seconds of 16 kHz mono signed 16-bit PCM. It uses the local provider exclusively and returns only a matched command or null. Neither audio nor transcripts are added to history. Long utterances and noisy rooms can prevent detection. The first command may have a cold start delay.

Only final, standalone English commands control the existing recorder. A plain start protects an unconfirmed draft. An explicit new recording replaces it. Stop submits for review, cancel discards capture. Finish or cancel an active take before starting another one. Live capture can be stopped or cancelled by voice. Cloud processing, audio retention, learning and confirmation checks stay independent.

The recognizer pauses during workshop playback and processing. It turns off on tab hiding, sign-out or leaving Communicate without active capture. When navigating during capture, the shared activity bar keeps voice control available until capture ends. Buttons remain available. Recognition can miss commands or respond to another speaker.

The stop command may be in recorded audio, including audio sent for transcription. Keep the original evidence. If both the transcript and suggestion end with a distinct spoken stop sentence, omit that sentence from the editable draft and show a notice with a restore button. Do not infer audio cut points or remove arbitrary words. Participants still need to evaluate command accessibility and false activation rates.
