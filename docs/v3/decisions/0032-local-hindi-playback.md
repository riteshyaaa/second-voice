# 0032 · Local Hindi playback for the Windows development workshop

The browser cannot speak Hindi offline when Windows only has local English voices. The loopback launcher now enables an optional CPU voice for Hindi and Hinglish. Selecting Automatic under Device only uses Priyamvada when installed. An explicitly selected matching browser voice takes precedence in the workshop. English uses browser speech as before. The microphone and suggestion providers are independent of playback.

The speech API checks ownership and confirmation before rendering and verifies the binding again before returning the WAV. Previews are fixed sentences. Synthesis runs in memory, with one active native call, a deadline and a 90-second audio limit. Cancelling playback prevents a late response from playing. A native call already in progress may continue until it returns. The browser revokes the temporary audio URL at completion, cancellation or failure. No new cloud permissions or stored speech files.

## Reproduce locally

Use the existing Windows ASR environment. Install `piper-tts==1.9.2` and `pathvalidate==3.3.1` using pip. Place `hi_IN-priyamvada-medium.onnx`, its `.onnx.json` configuration and MODEL_CARD from the [pinned voice directory](https://huggingface.co/rhasspy/piper-voices/tree/6992629d6fdfcf57cbf19cae34e747a532a390f6/hi/hi_IN/priyamvada/medium) in the ignored `models/piper-hi` directory. The service verifies both artifact hashes before loading. Start the normal local launcher, optionally with `--meta`. Use `SV_TEST_LOCAL_HINDI=1` with the local voice Chrome suite to exercise real WAV playback.

The [Piper engine](https://pypi.org/project/piper-tts/1.9.2/) uses GPL-3.0-or-later. The [Priyamvada model card](https://huggingface.co/rhasspy/piper-voices/blob/6992629d6fdfcf57cbf19cae34e747a532a390f6/hi/hi_IN/priyamvada/medium/MODEL_CARD) credits PravalX and identifies the training dataset as CC BY-NC-SA 4.0. This is a local development option only. Review licensing before any redistribution or commercial use. No weights ship in Git. Pronunciation, mixed-language quality and speaker hardware remain unverified.
