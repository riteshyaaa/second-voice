import { describe, expect, it } from "vitest";
import { asrLanguageHint, COMMUNICATION_LANGUAGES, languageLabel } from "../lib/language";

describe("communication language selection", () => {
  it("offers automatic detection and the currently wired languages", () => {
    expect(COMMUNICATION_LANGUAGES.map((item) => item.id)).toEqual(["auto", "en", "hi", "hinglish"]);
  });

  it("passes Hinglish to ASR as automatic language detection", () => {
    expect(asrLanguageHint("hinglish")).toBe("auto");
    expect(asrLanguageHint("en")).toBe("en");
    expect(asrLanguageHint("hi")).toBe("hi");
    expect(asrLanguageHint("auto")).toBe("auto");
  });

  it("does not label unknown recognition languages as English", () => {
    expect(languageLabel("bn")).toBe("Unsupported (bn)");
    expect(languageLabel("unknown")).toContain("Unknown");
  });
});
