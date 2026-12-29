import { describe, expect, it } from "vitest";
import { recordingCommand, withoutStopCommand } from "../lib/voiceCommands";

describe("English recording commands", () => {
  it.each([
    ["Start the recording.", "start"],
    ["Start recording", "start"],
    [" START   the new RECORDING! ", "new"],
    ["Start a new recording", "new"],
    ["Please stop recording", "stop"],
    ["Stop the recording.", "stop"],
    ["Cancel recording, please.", "cancel"],
  ])("recognizes %s", (phrase, command) => expect(recordingCommand(phrase)).toBe(command));

  it.each(["Don't cancel recording", "stop", "cancel", "I said start recording",
    "start recording the class", "recording", "stop recording and call Mum", "stop new recording",
    "speak confirmed text", "start recording. cancel recording."])("ignores %s", phrase => {
    expect(recordingCommand(phrase)).toBeNull();
  });

  it("only omits a separate trailing stop instruction from the draft", () => {
    expect(withoutStopCommand("Bring water. Stop the recording.")).toBe("Bring water.");
    for (const text of ["Never stop recording.", "Don't stop recording.", "Stop recording.", "Stop recording. Keep this."])
      expect(withoutStopCommand(text)).toBe(text);
  });
});
