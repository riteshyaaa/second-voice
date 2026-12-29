import { describe, expect, it } from "vitest";
import { correctedWords, draftWords, wordAlternatives } from "../lib/wordReview";

describe("draft word review", () => {
  it("preserves exact offsets for Hindi, mixed script, emojis and contractions", () => {
    const text = "☕ चाय, don't add चीनी।";
    const words = draftWords(text);
    expect(words.map(w => text.slice(w.start, w.end))).toEqual(["चाय", "don't", "add", "चीनी"]);
    expect(words.map(w => w.text)).toEqual(["चाय", "don't", "add", "चीनी"]);
  });

  it("only offers isolated changes and deduplicates readings", () => {
    expect(wordAlternatives("Please call Arav.", [
      "Please call Aarav!", "Please call Aarav", "Please ask Aarav", "Please call my brother",
    ])).toEqual([[], [], ["Aarav"]]);
  });

  it("counts inserted, removed and substituted words without counting punctuation", () => {
    expect(correctedWords("I want chai.", "I want चाय!")).toBe(1);
    expect(correctedWords("Call me", "Please call me now")).toBe(3);
    expect(correctedWords("चाय, चाय", "चाय।")).toBe(1);
    expect(correctedWords("okay", "okay!")).toBe(0);
  });
});
