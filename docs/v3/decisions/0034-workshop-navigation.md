# 0034 - Keep the current workshop in the signed-in tab

Accepted 2026-12-29

Leaving Communicate previously destroyed the microphone, live connection, pending requests and review state. Speakers need to move between tools without repeating an utterance.

The shared layout owns one workshop keyed by session ID. Other signed-in routes replace its editor with an activity bar. Stop finishes capture for review. Cancel discards capture. The bar exposes progress without showing private text. Calibration cannot start another recording while Communicate holds the microphone.

The existing client remains responsible for microphone access, upload consent, request cancellation and temporary replay. The API retains its storage and confirmation checks. No new browser storage or server job is created. Work requires the tab and document to remain alive. Refresh, closing the tab, opening the separate offline writer in the same tab, switching workshop IDs, leaving the signed-in area and signing out end continuity. A request already sent can still finish on the server.
