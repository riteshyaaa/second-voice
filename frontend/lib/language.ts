export const COMMUNICATION_LANGUAGES = [
  { id: "auto", label: "Detect automatically" },
  { id: "en", label: "English" },
  { id: "hi", label: "हिन्दी" },
  { id: "hinglish", label: "Hinglish" },
] as const;

export type CommunicationLanguage = (typeof COMMUNICATION_LANGUAGES)[number]["id"];

/** Whisper accepts language IDs for English/Hindi; Hinglish uses auto detection. */
export function asrLanguageHint(language: string): string {
  return language === "hinglish" ? "auto" : language;
}

export function languageLabel(language: string): string {
  if (language === "unknown") return "Unknown — choose a language";
  return COMMUNICATION_LANGUAGES.find((item) => item.id === language)?.label
    ?? `Unsupported (${language})`;
}
