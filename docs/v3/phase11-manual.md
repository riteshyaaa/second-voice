# Second Voice · Install, write and recover

## Set up while connected

1. Use the trusted HTTPS address for your installation. On a development desktop, localhost also works. An insecure LAN address on a phone may prevent offline setup. Use a regular browser profile.
2. Choose **Write offline** or open **/write** directly. No login is needed. Expand **Connection and installation**. Wait for **Offline writing initialized**. Bookmark /write. The first visit needs a connection.
3. On Android Chrome, open the three-dot menu and choose **Add to Home screen** and **Install** if offered. On iPhone or iPad in Safari, choose **Share**, **Add to Home Screen**, enable **Open as Web App** if offered and choose **Add**. On desktop Chrome or Edge use the install icon or the browser's app menu. Menu names vary. A bookmark works when no install option appears.
4. Open the new shortcut online once. Verify the initialization message in that window too. Test airplane mode before relying on it. Keep another communication method available.

## Communicate

Type or choose a quick phrase in an empty editor. Review every word. Choose **Show message** to present, **Edit message** to change it and **Clear** to remove it. Use **Display settings** for contrast, text and control size. These settings are shared by this browser. The message stays in this page. Leaving, switching accounts or closing it can erase the draft.

There is no speech, AI or account history in this view. Reconnecting will not send your words. Clear the screen before handing over a shared device.

## Recover

- If the full app stops responding, open the /write bookmark in a separate tab to avoid losing an existing draft. If setup never completed or the browser cleared site data, reconnect and repeat setup.
- If the browser is online and the server is unreachable, keep writing. Choose **Check connection** when ready. After recovery, open the full app and sign in if required. Check history and saved settings before repeating any interrupted request. Never assume an interrupted confirmation was accepted. Review the exact words again.
- If installation fails, check HTTPS, available space and browser site-storage permissions. Retry online. An update can wait safely. Choose **Check for update**, finish recording, review, editing and playback, then close all Second Voice windows and tabs before reopening.
- If the installation remains broken, finish work and sign out first. Removing site data can erase sign-in, preferences and offline support. Clear only this site's data using the browser's site settings, remove the shortcut if necessary and repeat setup online. Removing a shortcut alone may leave browser data.

## Owner verification · pending

Use synthetic text and a disposable account on an approved test origin. Record date, device, OS, browser version, install method, network state, assistive technology, timings and observed failures. Omit private content, credentials and recordings. Repeat on Android Chrome, iOS Safari and desktop, including a regular browser window and installed window where available.

1. With a fresh profile try first access disconnected. Record the browser failure. Connect and complete setup. Check icon cropping, opening route, browser chrome and standalone display mode. Separately identify shortcuts that open a normal browser tab.
2. Close the app, enable airplane mode, disable Wi-Fi and reopen from the icon. Reload /write and try /board. Verify the writing page, no private cards or previous messages and a clear connection status. Time launch to usable editor three times.
3. Use TalkBack, VoiceOver or a desktop screen reader. Try external keyboard and switch access. Traverse skip link, editor, board, display, edit and clear. Verify focus, one announcement per connection change, exact Hindi marks, Roman and mixed input, line breaks, rotation, reduced motion, contrast and 200% text. Check small screens and touch accuracy. Record assistance needed separately from automated evidence.
4. Reconnect with a draft visible. Verify no upload or playback. With internet available, stop only the disposable API and check again. Restore it. For a separate local-only test disconnect WAN while retaining the trusted LAN. Confirm /healthz routing and follow the [read-only Docker protocol](phase7a-local-docker.md). Use no cloud credentials. Check installed voice reporting. Only test audio through the full app with server-confirmed synthetic wording, explicit permission and comfortable volume. Record audible onset, stop and pronunciation separately.
5. Interrupt one operation at a time during recording, streaming, finalization, reconstruction, translation, confirmation, synthesis, playback and preference saving. Try cancellation and explicit retry. Record server outcome, retained edits, duplicate requests, stale results and unexpected speech. Stop on private disclosure or unconfirmed speech. No live external processing without separate authorization.
6. Open two tabs. Log out, change accounts and delete the disposable account in separate trials. Check Back, reload and offline launch. Verify no private content, token after logout, stale playback or draft from the other account. Inspect Cache Storage for only the versioned /write body. Check IndexedDB and browser storage against the [inventory](phase11-results.md#storage-and-risks).
7. In a test environment stage a compatible replacement while editing or playing. Verify no reload. Close one tab, then all clients. Reopen and check the new version. Interrupt an update and verify the last good version remains. Test site-data eviction only in a disposable profile. Record the need for online recovery.

## Operator rollback

On an authorized test origin, restore the last reviewed frontend and compatible API together, including the worker at the same URL, manifest and public assets. Keep worker responses uncached by intermediaries. Check for updates and close all clients after communication finishes. Verify the previous document version and cache cleanup on reopening. Deleting the worker URL does not revoke installed code. Isolate a suspected compromised origin and follow security incident procedures before asking users to reconnect.
