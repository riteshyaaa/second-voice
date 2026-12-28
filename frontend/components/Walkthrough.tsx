"use client";

import { useRef, useState } from "react";
import Strands from "./Strands";
import { Icon } from "./Brand";
import styles from "./walkthrough.module.css";

const stages = [
  ["Start with your words", "Start", "Example transcript", "Review words"],
  ["Review the wording", "Review", "Example edit", "Show message"],
  ["Choose how to share", "Share", "Example · shown on screen", "Start again"],
] as const;

const choices = ["water", "tea", "coffee"];

// Decorative, deterministic trace of the example. Drawn in a single SVG path.
const trace = Array.from({ length: 141 }, (_, index) => {
  const envelope = Math.sin(index * Math.PI / 140);
  const sample = Math.abs(Math.sin(index * .16) + .58 * Math.cos(index * .54) + .32 * Math.sin(index * .94));
  const height = 1 + Math.round(34 * sample * envelope);
  return `M${index * 6 + 2} ${70 - height}v${2 * height}`;
}).join(" ");

export default function Walkthrough() {
  const edit = useRef<HTMLButtonElement>(null);
  const [step, setStep] = useState(0);
  const [choice, setChoice] = useState(choices[0]);
  function select(index: number) {
    if (index === 0) setChoice(choices[0]);
    setStep(index);
  }

  return (
    <section id="how-it-works" className={styles.guide} aria-labelledby="walk-heading">
      <Strands fold={1} />
      <div className={`frame ${styles.layout}`}>
        <div className={styles.heading}>
          <h2 id="walk-heading">How it works</h2>
          <p>Follow one message from start to finish. Try changing a word as you go.</p>
        </div>
        <ol className={styles.steps}>
          {stages.map(([title, short], index) => (
            <li key={title}>
              <button onClick={() => select(index)} aria-label={title}
                aria-current={step === index ? "step" : undefined} aria-controls="illustration">
                <span className={styles.number}><Icon name={index===0?"mic":index===1?"pen":"screen"}/></span>
                <span className={styles.full}>{title}</span>
                <span className={styles.compact}>{short}</span>
              </button>
            </li>
          ))}
        </ol>
        <div id="illustration" className={styles.stage} data-step={step}>
          <div className={styles.visual} aria-live="polite" aria-atomic="true">
            <div className={styles.label}>
              <Icon name={step === 0 ? "mic" : step === 1 ? "pen" : "screen"}/>
              {stages[step][2]}
            </div>
            <div className={styles.message}>
              <div aria-hidden={step !== 0}>Could I… have some water?</div>
              {choices.map(word => (
                <div key={word} aria-hidden={step === 0 || choice !== word}>Could I have some <span>{word}</span>?</div>
              ))}
            </div>
            <svg className={styles.trace} viewBox="0 0 844 140" aria-hidden="true" preserveAspectRatio="none">
              <path d={trace} stroke="currentColor" strokeWidth="3.5" strokeLinecap="round"/>
            </svg>
          </div>
          <div className={styles.controls}>
            {/* Overlap the three instructions to reserve the tallest frame at any text size. */}
            <div className={styles.instructions}>
              <div aria-hidden={step !== 0}>
                <h3>Start with a request.</h3>
                <p>This sample starts with a pause. Review the words when you’re ready. No microphone needed.</p>
              </div>
              <div aria-hidden={step !== 1}>
                <h3>What would you like?</h3>
                <p>Choose a word to try it in the message.</p>
                <div className={styles.choices} role="group" aria-label="Example wording">
                  {choices.map(word => (
                    <button key={word} ref={choice === word ? edit : undefined} type="button" aria-pressed={choice === word}
                      onClick={() => setChoice(word)}>{word[0].toUpperCase() + word.slice(1)}</button>
                  ))}
                </div>
              </div>
              <div aria-hidden={step !== 2}>
                <h3>Share it your way.</h3>
                <p>Show your words on screen. To play them aloud in the app, confirm the message first.</p>
              </div>
            </div>
            <button className={styles.next} type="button" onClick={event => {
              select((step + 1) % stages.length);
              if (step === 0 && event.detail === 0) requestAnimationFrame(() => edit.current?.focus());
            }}>
              {stages[step][3]} <Icon name="arrow" />
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
