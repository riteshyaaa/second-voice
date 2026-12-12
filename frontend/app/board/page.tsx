"use client";
import RequireAuth from "@/components/RequireAuth";
import { useCallback, useEffect, useState } from "react";
import { playSpeech, usePlayback, stopSpeech } from "@/lib/playback";
import { api } from "@/lib/api";
import { CARD_CATEGORIES, groupCards, tapToSpeak, type Card } from "@/lib/cards";

export default function Board() {
  const [manage, setManage] = useState(false);
  const [cards, setCards] = useState<Card[]>([]);
  const [filter, setFilter] = useState("");
  const [staging, setStaging] = useState("Tap a card to speak it.");
  const playback = usePlayback();
  const [error, setError] = useState("");
  const [label, setLabel] = useState("");
  const [phrase, setPhrase] = useState("");
  const [lang, setLang] = useState("en");


  const load = useCallback(async () => {
    try {
      setCards((await api.cards()) as Card[]);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load cards.");
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  function tap(card: Card) {
    setStaging(card.phrase);
    setError("");
    void playSpeech(signal => tapToSpeak(card, signal), playback.report);
  }

  async function toggleFav(card: Card) {
    try {
      await api.patchCard(card.id, { favorite: !card.favorite });
      setCards((prev) => prev.map((c) => (c.id === card.id ? { ...c, favorite: !c.favorite } : c)));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not update favorite.");
    }
  }

  async function remove(id: number) {
    try {
      await api.delCard(id);
      setCards((prev) => prev.filter((c) => c.id !== id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not delete card.");
    }
  }

  async function add(e: React.FormEvent) {
    e.preventDefault();
    if (!label.trim() || !phrase.trim()) return;
    try {
      const c = (await api.addCard({ label: label.trim(), phrase: phrase.trim(), language: lang })) as Card;
      setCards((prev) => [...prev, c]);
      setLabel("");
      setPhrase("");
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add card.");
    }
  }

  const groups = groupCards(cards.filter((c) => !filter || c.category === filter));

  return (
    <RequireAuth>
    <div className="w-full px-margin py-space-xl max-w-7xl mx-auto flex flex-col gap-space-lg">
      <div>
        <h1 className="font-headline-lg text-headline-lg text-on-surface">Communication board</h1>
        <p className="font-body-sm text-body-sm text-on-surface-variant">Tapping a card confirms it and speaks it through your account history. Nothing speaks before you tap.</p>
      </div>

      <div className="bg-surface-container-high rounded-xl p-space-md">
        <span className="font-label-sm text-label-sm uppercase tracking-wider text-on-surface-variant">Selected phrase</span>
        <p className="font-body-xl text-body-xl text-primary font-medium min-h-[3rem]" role="status">{staging}</p>
        <div className="flex gap-space-sm mt-2 items-center">
          <span role="status">{playback.status}</span>
          <button onClick={stopSpeech} className="min-h-[56px] px-space-md bg-surface-container rounded-xl font-semibold" aria-label="Stop speech">Stop</button>
        </div>
      </div>

      {playback.busy && <button className="sticky top-2 bg-surface z-10" onClick={stopSpeech}>Stop playback</button>}
      {error && <div role="alert" className="actions"><p className="text-error">{error}</p><button onClick={load}>Reload board</button></div>}

      <div className="flex flex-wrap gap-2" role="group" aria-label="Filter by category">
        <button aria-pressed={!filter} onClick={() => setFilter("")} className={`min-h-[48px] px-4 rounded-full font-semibold ${!filter ? "bg-primary text-on-primary" : "bg-surface-container"}`}>All</button>
        {CARD_CATEGORIES.map((c) => (
          <button key={c} aria-pressed={filter === c} onClick={() => setFilter(filter === c ? "" : c)} className={`min-h-[48px] px-4 rounded-full font-semibold ${filter === c ? "bg-primary text-on-primary" : "bg-surface-container"}`}>{c}</button>
        ))}
      </div>

      <button aria-pressed={manage} onClick={() => setManage(!manage)}>Manage cards</button>
      {groups.map((g) => (
        <section key={g.key} aria-label={g.title}>
          <h2 className="font-headline-sm text-headline-sm text-on-surface mb-2">{g.title}</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-space-sm">
            {g.cards.map((c) => (
              <div key={c.id} className={`text-left min-h-[9rem] p-space-md rounded-xl flex flex-col gap-1 ${c.category === "emergency" ? "bg-error-container text-on-error-container" : "bg-surface-container"}`}>
                <button onClick={() => tap(c)} disabled={playback.busy} className="text-left flex flex-col gap-1 flex-1" aria-label={`Speak: ${c.phrase} (${c.label})`} lang={c.language === "hi" ? "hi" : undefined}>
                  <span className="text-[24px]" aria-hidden>{c.emoji || ""}</span>
                  <span className="font-headline-sm text-headline-sm font-semibold">{c.label}</span>
                  {c.label !== c.phrase && <span className="block break-words">{c.phrase}</span>}
                  {c.label_native && <span className="font-body-sm text-body-sm">{c.label_native}</span>}
                </button>
                <div className="flex gap-2 mt-1">
                  <button onClick={() => toggleFav(c)} aria-pressed={c.favorite} aria-label={c.favorite ? `Remove ${c.label} from favorites` : `Add ${c.label} to favorites`} className="min-h-[44px] min-w-[44px] rounded-lg font-semibold">{c.favorite ? "★" : "☆"}</button>
                  {manage && <button onClick={() => { if (confirm("Delete this card?")) remove(c.id); }} aria-label={`Delete ${c.label}`} className="min-h-[44px] min-w-[44px] rounded-lg opacity-70">Delete</button>}
                </div>
              </div>
            ))}
          </div>
        </section>
      ))}

      <h2>Add a phrase</h2>
      <form className="bg-surface-container p-space-md rounded-xl flex flex-col lg:flex-row gap-2" onSubmit={add}>
        <label className="flex-1">Card label<input required aria-label="Card label" className="w-full rounded-lg px-4 py-3 min-h-[52px]" value={label} onChange={(e) => setLabel(e.target.value)} placeholder="For example, water" /></label>
        <label className="flex-[2]">Card phrase<input required aria-label="Card phrase" className="w-full rounded-lg px-4 py-3 min-h-[52px]" value={phrase} onChange={(e) => setPhrase(e.target.value)} placeholder="Exact phrase to speak" /></label>
        <label>Card language<select aria-label="Card language" value={lang} onChange={(e) => setLang(e.target.value)} className="block w-full rounded-lg px-4 py-3 min-h-[52px]">
          <option value="en">English</option>
          <option value="hi">Hindi</option>
        </select></label>
        <button className="min-h-[52px] px-space-lg bg-primary text-on-primary rounded-xl font-semibold" type="submit">Add card</button>
      </form>
    </div>
    </RequireAuth>
  );
}
