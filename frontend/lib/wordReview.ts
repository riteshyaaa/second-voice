export function draftWords(text: string) {
  // Keep combining marks, contractions and Devanagari joiners attached.
  return Array.from(text.matchAll(/[\p{L}\p{N}][\p{L}\p{N}\p{M}\u200c\u200d]*(?:['’][\p{L}\p{N}\p{M}]+)*/gu),
    m => ({ text: m[0], start: m.index!, end: m.index! + m[0].length }));
}

export function wordAlternatives(text: string, readings: string[]) {
  const words = draftWords(text);
  const choices = words.map(() => new Set<string>());
  for (const reading of readings.slice(0, 10)) {
    const other = draftWords(reading);
    if (words.length !== other.length) continue;
    const changes = words.flatMap((w, i) =>
      w.text.toLowerCase() === other[i].text.toLowerCase() ? [] : [i]);
    if (changes.length === 1) choices[changes[0]].add(other[changes[0]].text);
  }
  return choices.map(c => [...c].slice(0, 3));
}

// Minimum word edits in the final draft. Never log keystrokes or text.
export function correctedWords(before: string, after: string) {
  const left = draftWords(before), right = draftWords(after);
  const row = Array.from({ length: right.length + 1 }, (_, i) => i);
  for (const [i, a] of left.entries()) {
    let previous = row[0];
    row[0] = i + 1;
    right.forEach((b, j) => {
      const above = row[j + 1];
      row[j + 1] = Math.min(above + 1, row[j] + 1, previous + Number(a.text !== b.text));
      previous = above;
    });
  }
  return row[right.length];
}
