"use client";
import Link from "next/link";
import CorrectionReview from "@/components/CorrectionReview";
import PersonalizationControls from "@/components/PersonalizationControls";
import RequireAuth from "@/components/RequireAuth";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Stats = {
  words_learned: number; corrections_approved: number; suggestions_accepted: number;
  suggestions_rejected: number; suggestions_total: number; acceptance_rate: number;
  languages_used: Record<string, number>;
  frequent_phrases: { phrase: string; count: number }[];
  top_vocabulary: { term: string; times_used: number }[];
};

type Review = {
  vocabulary: { id: number; term: string; language: string; status: string; source: string; times_used: number; actions: string[] }[];
  correction_patterns: { rank: number; from: string; to: string; count: number; ambiguous: boolean; sources: string[] }[];
  suggestion_stats: { suggestions_total: number; suggestions_accepted: number; suggestions_rejected: number; acceptance_rate: number; false_personalizations: number; unwanted_rate: number };
  calibration_clips: { id: number; prompt_text: string; consent_granted: boolean; status: string }[];
  calibration_note: string;
};

export default function Learn() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [review, setReview] = useState<Review | null>(null);
  const [message, setMessage] = useState("");
  const [sample, setSample] = useState("I want meet doctor");
  const [demo, setDemo] = useState<Record<string, { text?: string; explanation?: string; provider?: string; note?: string }> | null>(null);

  useEffect(() => {
    api.stats().then((s) => setStats(s as Stats)).catch(e => setMessage(e.message));
    api.review().then((r) => setReview(r as Review)).catch(e => setMessage(e.message));
  }, []);

  return (
    <RequireAuth>
    <div className="space-y-5 shell learning">
      <h1 className="tool-heading font-serif text-3xl">Your <em>personalization</em></h1>
      <p className="text-lg">Review the words and corrections you approved. Remove entries you no longer want to use.</p>
      <PersonalizationControls />
      <CorrectionReview onChange={() => { api.review().then(r => setReview(r as Review)).catch(e => setMessage(e.message)); api.stats().then(s => setStats(s as Stats)).catch(e => setMessage(e.message)); }} />
      <p role="status">{message}</p>
      <p>These counts track which suggestions you accepted. They cannot measure speech recognition accuracy.</p>
      {!stats ? <p className="text-lg">Loading…</p> : (
        <div className="grid sm:grid-cols-3 gap-3 readings">
          {[
            ["Words learned", stats.words_learned],
            ["Corrections approved", stats.corrections_approved],
            ["Acceptance rate", `${Math.round(stats.acceptance_rate * 100)}% (${stats.suggestions_accepted}/${stats.suggestions_total})`],
          ].map(([k, v]) => (
            <div key={k as string} className="card"><p className="text-base opacity-70">{k}</p><p className="font-serif text-3xl">{v}</p></div>
          ))}
        </div>
      )}
      {stats && (
        <div className="usage-summary">
          <section>
            <h2 className="font-serif text-2xl">Languages used</h2>
            <p className="text-lg mt-1">{Object.entries(stats.languages_used).map(([l, n]) => `${l}: ${n}`).join(" · ") || "No language recorded yet."}</p>
          </section>
          <section>
            <h2 className="font-serif text-2xl">Top vocabulary</h2>
            {stats.top_vocabulary.length === 0 && <p>No vocabulary used yet.</p>}
            <ul className="list-disc ml-6 text-lg">{stats.top_vocabulary.map((v) => <li key={v.term}>{v.term} (used {v.times_used}×)</li>)}</ul>
          </section>
        </div>
      )}
      {review && review.correction_patterns.length > 0 && (
        <section className="card">
          <h2 className="font-serif text-2xl">Corrections you repeat, ranked</h2>
          <p className="text-lg mt-1">Most-used first. These may influence unconfirmed suggestions when personalization is enabled — remove the underlying correction to stop one.</p>
          <ol className="mt-2 space-y-2 text-lg">
            {review.correction_patterns.map((p) => (
              <li key={`${p.from}-${p.to}`}>
                <span className="font-semibold">#{p.rank} “{p.from}” → “{p.to}”</span> ({p.count}×)
                {p.ambiguous && <span> — ambiguous: this has led to more than one reading</span>}
              </li>
            ))}
          </ol>
        </section>
      )}
      {review && (
        <section className="card">
          <h2 className="font-serif text-2xl">Your vocabulary</h2>
          {review.vocabulary.length === 0 && <p className="text-lg mt-1">No words saved yet. <Link href="/vocabulary">Add a word or name</Link></p>}
          <ul className="mt-1 space-y-1 text-lg">
            {review.vocabulary.map((v) => (
              <li key={v.id}>{v.term} <span className="opacity-70">({v.language}, {v.status}, used {v.times_used}×)</span></li>
            ))}
          </ul>
          <p className="text-lg mt-2 opacity-70">Edit or remove entries on the vocabulary page. Calibration: {review.calibration_note}</p>
        </section>
      )}
      <section className="card" aria-label="Evaluation demo">
        <p>This local text-only illustration does not run ASR, contact a cloud model or measure acoustic effectiveness.</p>
        <h2 className="font-serif text-2xl">Compare example suggestions</h2>
        <div className="mt-2 flex gap-2">
          <input aria-label="Sample transcript" className="flex-1 text-lg border rounded-lg px-4 py-3" value={sample} onChange={(e) => setSample(e.target.value)} />
          <button className="btn-big bg-ink text-white" onClick={() => api.pipelineDemo(sample).then((d) => setDemo(d as never)).catch(e => setMessage(e.message))}>Compare</button>
        </div>
        {demo && (
          <dl className="mt-3 space-y-2 text-lg">
            <div><dt className="font-semibold">1 · Supplied text</dt><dd>{demo.baseline_asr?.text}</dd></div>
            <div><dt className="font-semibold">2 · General text rules</dt><dd>{demo.context_heavy?.text}</dd></div>
            <div><dt className="font-semibold">3 · Conservative rules</dt><dd>{demo.evidence_first?.text} — {demo.evidence_first?.explanation}</dd></div>
            <div><dt className="font-semibold">4 · Personalized ({demo.personalized?.provider})</dt><dd>{demo.personalized?.text}</dd></div>
            <p className="opacity-70">These examples only display text.</p>
          </dl>
        )}
      </section>
    </div>
    </RequireAuth>
  );
}
