// Public examples mirror the fixed speech endpoint. Layout and color tokens live in globals.css.
export const LANG_DATA = {
  english: {
    label: "English",
    raw: "Pl-ease... call... doc-tor... now",
    clean: "Please contact the attending physician immediately.",
    translation: "",
  },
  hindi: {
    label: "Hindi",
    raw: "ह-म-को... चाई... दी-जी-ए... ग-रम",
    clean: "कृपया मुझे एक कप गर्म चाय दीजिए।",
    translation: "Please give me a cup of hot tea.",
  },
  hinglish: {
    label: "Hinglish",
    raw: "Mujhe... wa-ter... cha-hi-ye... bohot jaldi",
    clean: "मुझे पानी चाहिए, कृपया थोड़ा जल्दी दीजिए।",
    translation: "I need some water, please bring it quickly.",
  },
  hero: {
    label: "Bilingual",
    raw: "Mujhe wa-ter chai-ye",
    clean: "मुझे पानी चाहिए. I would like some water, please.",
    translation: "",
  },
} as const;

export type LangKey = keyof typeof LANG_DATA;

export const CLIP_DATA = {
  A: {
    label: "Clip A: Hydration Request",
    verbatim: "I... n-eed wa...ter (<breath 0.4s>) pl-ease now",
    clearEn: "I need a glass of water, please right away.",
    clearHi: "मुझे कृपया तुरंत एक गिलास पानी चाहिए।",
    rationale: 'Corrected phonetic slurring on "wa...ter", bridged breath interval, and applied user hydration habit context.',
  },
  B: {
    label: "Clip B: Work Standup",
    verbatim: "S-yync... re-poort done (<tremor pause>) pu-shed c-oode",
    clearEn: "I have finished my sync report and pushed the latest updates to repository.",
    clearHi: "मैंने अपनी सिंक रिपोर्ट पूरी कर ली है और कोड पुश कर दिया है।",
    rationale: "Rebuilt tech phrasing; mapped 'pu-shed c-oode' to daily standup vocabulary dictionary.",
  },
  C: {
    label: "Clip C: Medication Time",
    verbatim: "T-ime p-ill (<hesitation>) af-ter lu-nch",
    clearEn: "Is it time for my afternoon medication after lunch?",
    clearHi: "क्या दोपहर के भोजन के बाद की दवा लेने का समय हो गया है?",
    rationale: "Cross-referenced user medical regimen schedule for lunchtime pill inquiry.",
  },
} as const;

export type ClipKey = keyof typeof CLIP_DATA;
