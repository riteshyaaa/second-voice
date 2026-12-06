import { describe, expect, it } from "vitest";
import { asrLanguageHint, COMMUNICATION_LANGUAGES, languageLabel } from "../lib/language";

describe("communication language selection", () => {
  it("offers only the currently wired English, Hindi and Hinglish routes", () => {
    expect(COMMUNICATION_LANGUAGES.map((item) => item.id)).toEqual(["en", "hi", "hinglish"]);
  });

  it("passes Hinglish to ASR as automatic language detection", () => {
    expect(asrLanguageHint("hinglish")).toBe("auto");
    expect(asrLanguageHint("en")).toBe("en");
    expect(asrLanguageHint("hi")).toBe("hi");
  });

  it("does not label unknown recognition languages as English", () => {
    expect(languageLabel("bn")).toBe("Unsupported (bn)");
  });
});
