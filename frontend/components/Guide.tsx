import { Icon } from "./Brand";

export default function Guide() {
  return (
    <div className="stack guide">
      <section>
        <h2><Icon name="keys"/>Communicate in your own words</h2>
        <p>
          Type a message and choose <strong>Show message</strong> to display it without AI. On the board, review a phrase first.
          Choosing <strong>Confirm and speak card</strong> saves it to history and requests playback.
        </p>
      </section>
      <section>
        <h2><Icon name="mic"/>Record at your pace</h2>
        <p>
          Allow the microphone when asked. Pause and resume as needed. Finish to review, or cancel to discard unsent
          audio. Live words can change.
        </p>
      </section>
      <section>
        <h2><Icon name="check"/>Check before speaking</h2>
        <p>
          Compare the original and suggestion. Correct mistakes or keep your words. Confirm the exact message, then choose
          Speak. Use Stop to interrupt playback.
        </p>
      </section>
      <section>
        <h2><Icon name="settings"/>Choose what to share</h2>
        <p>
          Recording and Understand send input to the app server. Local processing can run there. External providers need
          separate permission. Device speech uses an installed voice after authorization.
        </p>
        <p>
          Transcripts and confirmed messages stay in account history. Saving audio for replay is optional and revocable.
          Personalization and calibration are optional. Training requires separate consent.
        </p>
      </section>
    </div>
  );
}
