import { describe, expect, it, vi, beforeEach } from "vitest";
import { groupCards, resolveAudioUrl, tapToSpeak, type Card } from "../lib/cards";
import { api } from "../lib/api";

const card = (over: Partial<Card> = {}): Card => ({
  id: 1, label: "Water", label_native: null, language: "en",
  emoji: "", category: "needs", phrase: "I need water", favorite: false, ...over,
});

describe("groupCards", () => {
  it("puts favorites first, then categories, then unknown ones", () => {
    const groups = groupCards([
      card({ id: 1, category: "needs" }),
      card({ id: 2, category: "personal", favorite: true }),
      card({ id: 3, category: "custom-thing" }),
    ]);
    expect(groups.map((g) => g.key)).toEqual(["favorites", "needs", "other"]);
    expect(groups[0].cards.map((c) => c.id)).toEqual([2]);
  });

  it("drops empty categories and returns [] for no cards", () => {
    expect(groupCards([])).toEqual([]);
    const groups = groupCards([card({ id: 1, category: "emergency" })]);
    expect(groups.map((g) => g.key)).toEqual(["emergency"]);
  });
});

describe("resolveAudioUrl", () => {
  it("prefixes relative backend paths and keeps absolute URLs", () => {
    expect(resolveAudioUrl("/api/v1/speech/audio/3")).toContain("/api/v1/speech/audio/3");
    expect(resolveAudioUrl("https://cdn.example/a.mp3")).toBe("https://cdn.example/a.mp3");
    expect(resolveAudioUrl("data:audio/wav;base64,UklGRg==")).toBe("data:audio/wav;base64,UklGRg==");
  });
});

describe("cards api client", () => {
  const seen: string[] = [];
  beforeEach(() => {
    seen.length = 0;
    vi.stubGlobal("fetch", async (url: string) => {
      seen.push(url);
      const body = url.includes("/speak")
        ? { audio_url: "/api/v1/speech/audio/9", fallback: false, confirmed_text: "I need water", confirmed_language: "en" }
        : [{ id: 1 }];
      return { ok: true, status: 200, text: async () => JSON.stringify(body) };
    });
  });

  it("builds category and favorites query strings", async () => {
    await api.cards("needs");
    await api.cards("", true);
    expect(seen[0]).toContain("/api/v1/cards?category=needs");
    expect(seen[1]).toContain("/api/v1/cards?favorites=true");
  });

  it("refuses legacy server audio and stale card words", async () => {
    await expect(tapToSpeak(card())).rejects.toThrow("Card changed");
    vi.stubGlobal("fetch", async () => ({
      ok: true, status: 200, text: async () => JSON.stringify({audio_url:"", fallback:true, confirmed_text:"new", confirmed_language:"en"})
    }));
    await expect(tapToSpeak(card())).rejects.toThrow("Card changed");
    expect((await tapToSpeak(card({phrase:"new"}))).confirmed_text).toBe("new");
  });

  it("refuses browser speech when the server omits confirmed text", async () => {
    vi.stubGlobal("fetch", async () => ({
      ok: true, status: 200, text: async () => JSON.stringify({ audio_url: "", fallback: true }),
    }));
    await expect(tapToSpeak(card())).rejects.toThrow("confirmed text");
  });
});
