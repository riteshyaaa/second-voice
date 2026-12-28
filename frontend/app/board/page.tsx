"use client";
import { phrases } from "@/components/PhraseSymbols";
import { Icon } from "@/components/Brand";
import RequireAuth from "@/components/RequireAuth";
import { useCallback, useEffect, useRef, useState } from "react";
import { playSpeech, usePlayback, stopSpeech } from "@/lib/playback";
import { api } from "@/lib/api";
import { CARD_CATEGORIES, groupCards, tapToSpeak, type Card } from "@/lib/cards";

function PhraseSymbol({ emoji }: { emoji: string }) {
  if (!emoji) return null;
  if (!Object.prototype.hasOwnProperty.call(phrases, emoji)) return <span aria-hidden>{emoji}</span>;
  return <svg className="phrase-symbol" aria-hidden="true" viewBox="0 0 256 256" width="34" height="34" fill="currentColor">
    {phrases[emoji as keyof typeof phrases]}
  </svg>;
}

export default function Board() {
  return <RequireAuth><OwnerBoard /></RequireAuth>;
}

function OwnerBoard() {
  const [manage, setManage] = useState(false);
  const [cards, setCards] = useState<Card[]>([]);
  const [filter, setFilter] = useState("");
  const [selected, setSelected] = useState<Card | null>(null);
  const [draft, setDraft] = useState("");
  const [search, setSearch] = useState("");
  const editor = useRef<HTMLTextAreaElement>(null);
  const display = useRef<HTMLDialogElement>(null);
  const origin = useRef<HTMLButtonElement | null>(null);
  const languageTouched = useRef(false);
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

  useEffect(() => {
    void api.prefs().then(value => {
      const prefs = value as { preferred_language?: string; output_language?: string };
      const language = prefs.preferred_language === "auto" ? prefs.output_language : prefs.preferred_language;
      if (!languageTouched.current && (language === "hi" || language === "hinglish")) setLang(language);
    }).catch(() => setError("Language preference unavailable. Check the card language."));
  }, []);

  function cancel() {
    stopSpeech();
    display.current?.close();
    setSelected(null);
    setDraft("");
    origin.current?.focus();
  }

  function choose(card: Card, button: HTMLButtonElement) {
    if (draft && !confirm("Replace your current message with this card?")) return;
    stopSpeech();
    origin.current = button;
    setSelected(card);
    setDraft(card.phrase);
    editor.current?.focus();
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
      if (selected?.id === id) cancel();
      setCards((prev) => prev.filter((c) => c.id !== id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not delete card.");
    }
  }

  async function add(e: React.FormEvent) {
    e.preventDefault();
    if (!label.trim() || !phrase.trim()) return;
    try {
      const c = (await api.addCard({ label: label.trim(), phrase, language: lang })) as Card;
      setCards((prev) => [...prev, c]);
      setLabel("");
      setPhrase("");
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add card.");
    }
  }

  const groups = groupCards(cards.filter((c) => (!filter || c.category === filter) &&
    [c.label, c.label_native, c.phrase].some(text => text?.toLowerCase().includes(search.trim().toLowerCase()))));

  return (

    <div className="shell stack board">
      <div>
        <h1 className="tool-heading mb-3">Communication <em>board</em></h1>
        <p className="text-on-surface-variant">Pick a card or type your own message. Only phrases you confirm for speech are saved in your history.</p>
        <a className="inline-block underline py-3" href="/write">Open the offline English and Hindi board (leaves this page)</a>
      </div>

      <div className="board-layout">
        <div className="board-editor panel">
          <label><span className="write-label"><Icon name="pen"/>Review message</span>
            <textarea ref={editor} dir="auto" autoComplete="off" spellCheck={false} rows={3} maxLength={4000}
              className="block w-full rounded-xl p-3 my-2" value={draft}
              onChange={event => { stopSpeech(); setDraft(event.target.value); }} />
          </label>
          {selected && <p>Card language · {selected.language}. Edits are for display only. The saved card stays unchanged.</p>}
          <div className="actions">
            <button disabled={!draft.trim()} className="bg-primary text-on-primary rounded-xl p-3"
              onClick={() => { stopSpeech(); display.current?.showModal(); }}><Icon name="screen"/>Show message</button>
            {selected && <button disabled={playback.busy || selected.phrase !== draft}
              onClick={() => void playSpeech(signal => tapToSpeak(selected, signal), playback.report)}>Confirm and speak card</button>}
            <button onClick={stopSpeech} aria-label="Stop speech"><Icon name="stop"/>Stop</button>
            <button onClick={cancel}>Cancel and clear</button>
          </div>
          <p role="status">{playback.status}</p>
          <dialog ref={display} style={{width:"100vw", maxWidth:"100vw", height:"100dvh", maxHeight:"100dvh"}} className="p-5 bg-surface text-on-surface" aria-label="Presented message">
            <div className="actions">
              <button onClick={() => display.current?.close()}>Edit message</button>
              <button onClick={cancel}>Stop showing and clear</button>
            </div>
            <p dir="auto" className="whitespace-pre-wrap [overflow-wrap:anywhere] text-4xl mt-6">{draft}</p>
          </dialog>
        </div>
        <div className="stack library">
        <label>Search account cards
          <input type="search" className="block w-full rounded-xl p-3" value={search} onChange={e => setSearch(e.target.value)} />
        </label>
        {!groups.length && <p role="status">No cards to show.</p>}

        {playback.busy && <button className="sticky top-2 bg-surface z-10" onClick={stopSpeech}>Stop playback</button>}
        {error && <div role="alert" className="actions"><p className="text-error">{error}</p><button onClick={load}>Reload board</button></div>}

        <div className="board-categories flex flex-wrap gap-2" role="group" aria-label="Filter by category">
          <button aria-pressed={!filter} onClick={() => setFilter("")} className={`min-h-[48px] px-4 rounded-full font-semibold ${!filter ? "bg-primary text-on-primary" : "bg-surface-container"}`}>All</button>
          {CARD_CATEGORIES.map((c) => (
            <button key={c} aria-pressed={filter === c} onClick={() => setFilter(filter === c ? "" : c)} className={`min-h-[48px] px-4 rounded-full font-semibold ${filter === c ? "bg-primary text-on-primary" : "bg-surface-container"}`}>{c}</button>
          ))}
        </div>

        <button className="self-start" aria-pressed={manage} onClick={() => setManage(!manage)}>Manage cards</button>
        {groups.map((g) => (
          <section key={g.key} aria-label={g.title}>
            <h2 className="font-headline-sm text-headline-sm text-on-surface mb-2">{g.title}</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-space-sm">
              {g.cards.map((c) => (
                <div key={c.id} data-selected={selected?.id === c.id} className={`min-w-0 [overflow-wrap:anywhere] text-left min-h-[9rem] p-space-md rounded-xl flex flex-col gap-1 ${c.category === "emergency" ? "bg-error-container text-on-error-container" : "bg-surface-container"}`}>
                  <button onClick={event => choose(c, event.currentTarget)} className="text-left flex flex-col gap-1 flex-1" aria-label={`Review: ${c.phrase} (${c.label})`} lang={c.language === "hi" ? "hi" : undefined}>
                    <PhraseSymbol emoji={c.emoji}/>
                    <span className="font-headline-sm text-headline-sm font-semibold">{c.label}</span>
                    {c.label !== c.phrase && <span className="block break-words">{c.phrase}</span>}
                    {c.label_native && <span className="font-body-sm text-body-sm">{c.label_native}</span>}
                  </button>
                  <div className="flex flex-wrap gap-2 mt-1">
                    <button onClick={() => toggleFav(c)} aria-pressed={c.favorite} aria-label={c.favorite ? `Remove ${c.label} from favorites` : `Add ${c.label} to favorites`} className="min-h-[44px] min-w-[44px] rounded-lg font-semibold"><Icon name="favorite"/></button>
                    {manage && <button onClick={() => { if (confirm("Delete this card?")) remove(c.id); }} aria-label={`Delete ${c.label}`} className="min-h-[44px] min-w-[44px] rounded-lg opacity-70">Delete</button>}
                  </div>
                </div>
              ))}
            </div>
          </section>
        ))}

        </div>
      </div>
      <h2>Add a phrase</h2>
      <form className="bg-surface-container p-space-md rounded-xl flex flex-col lg:flex-row gap-2" onSubmit={add}>
        <label className="flex-1">Card label<input required maxLength={200} aria-label="Card label" className="w-full rounded-lg px-4 py-3 min-h-[52px]" value={label} onChange={(e) => setLabel(e.target.value)} placeholder="For example, water" /></label>
        <label className="flex-[2]">Card phrase<input required maxLength={500} aria-label="Card phrase" className="w-full rounded-lg px-4 py-3 min-h-[52px]" value={phrase} onChange={(e) => setPhrase(e.target.value)} placeholder="Exact phrase to speak" /></label>
        <label>Card language<select aria-label="Card language" value={lang} onChange={(e) => { languageTouched.current = true; setLang(e.target.value); }} className="block w-full rounded-lg px-4 py-3 min-h-[52px]">
          <option value="en">English</option>
          <option value="hi">Hindi</option><option value="hinglish">Hinglish</option>
        </select></label>
        <button className="min-h-[52px] px-space-lg bg-primary text-on-primary rounded-xl font-semibold" type="submit">Add card</button>
      </form>
    </div>

  );
}
