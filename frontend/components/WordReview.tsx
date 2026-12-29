"use client";

import { useRef, useState } from "react";
import { draftWords, wordAlternatives } from "@/lib/wordReview";

type Question = {
  id: string;
  span?: string;
  whole?: boolean;
  question: string;
  options: { id: string; label: string; source: string }[];
};

type Props = {
  text: string;
  readings: string[];
  questions: Question[];
  answer: (id: string, kind: string, value: string) => void;
  replace: (next: string) => void;
};

export default function WordReview({ text, readings, questions, answer, replace }: Props) {
  const words = draftWords(text);
  const choices = wordAlternatives(text, readings);
  const [index, select] = useState(-1);
  const [value, type] = useState("");
  const buttons = useRef<(HTMLButtonElement | null)[]>([]);
  const questionFor = (word: string) => questions.find(q => {
    if (q.whole || !q.span) return false;
    const span = draftWords(q.span);
    return span.length === 1 && span[0].text.toLowerCase() === word.toLowerCase()
      && words.filter(w => w.text.toLowerCase() === word.toLowerCase()).length === 1;
  });
  const active = words[index];
  const question = active && questionFor(active.text);
  if (!words.length || words.length > 80) return null;
  const uncertain = words.map((w, i) => !!questionFor(w.text) || !!choices[i].length);
  function close() {
    select(-1);
    buttons.current[index]?.focus();
  }
  function apply(next: string) {
    if (!active || !next.trim()) return;
    if (question) answer(question.id, "type", next.trim());
    else replace(text.slice(0, active.start) + next.trim() + text.slice(active.end));
    close();
  }
  return (
    <section className="stack word-review" aria-label="Correct a word">
      <strong>Tap a word to change it</strong>
      {uncertain.some(Boolean) && <p>Underlined words have another reading to check.</p>}
      <div className="flex flex-wrap gap-2">
        {words.map((w, i) => (
          <button key={i} type="button" ref={node => { buttons.current[i] = node; }}
            aria-label={`Edit word ${i + 1}, ${w.text}${uncertain[i] ? ", check reading" : ""}`}
            aria-pressed={index === i}
            className={index === i ? "action" : ""}
            style={{ textDecoration: uncertain[i] ? "underline dotted" : "none", textUnderlineOffset: "5px",
              minHeight: 44, maxWidth: "100%", overflowWrap: "anywhere" }}
            onClick={() => { select(i === index ? -1 : i); type(w.text); }}>
            {w.text}
          </button>
        ))}
      </div>
      {active && (
        <div className="stack rounded-lg bg-surface-container-lowest p-space-md" role="group"
          aria-label={`Change word ${index + 1}`} onKeyDown={e => { if (e.key === "Escape") close(); }}>
          <strong>{question?.question ?? `Change “${active.text}”`}</strong>
          <div className="actions">
            {question ? question.options.map(o =>
              <button type="button" key={o.id} title={o.source}
                onClick={() => { answer(question.id, "select", o.id); close(); }}>Preview “{o.label}”</button>
            ) : choices[index].map(v =>
              <button type="button" key={v} onClick={() => apply(v)}>Use “{v}”</button>)}
          </div>
          <label>Replacement for word {index + 1}
            <input value={value} maxLength={200} autoComplete="off" spellCheck={false}
              onChange={e => type(e.target.value)}
              onKeyDown={e => {
                if (e.key === "Enter" && !e.nativeEvent.isComposing) { e.preventDefault(); apply(value); }
              }} />
          </label>
          <div className="actions">
            <button type="button" disabled={!value.trim()} onClick={() => apply(value)}>
              {question ? "Preview replacement" : "Replace word"}
            </button>
            <button type="button" onClick={close}>Cancel word edit</button>
          </div>
        </div>
      )}
    </section>
  );
}
