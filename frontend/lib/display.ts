import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";

export type Preferences = Record<string, string | number | boolean>;
export function applyDisplay(p: Preferences) {
  const root = document.documentElement;
  root.classList.toggle("scaled-text", Number(p.font_scale) > 1);
  root.style.setProperty("--font-scale", String(Math.min(2, Math.max(1, Number(p.font_scale) || 1))));
  root.classList.toggle("high-contrast", p.high_contrast === true);
  root.classList.toggle("reduced-motion", p.reduced_motion === true);
}

const choices = {
  theme: ["system", "light", "dark"],
  spacing: ["normal", "compact", "roomy"],
  large: ["false", "true"],
};
type LayoutKey = keyof typeof choices;
const defaults = { theme: "light", spacing: "normal", large: "false" };

export function useLayoutChoices() {
  const path = usePathname();
  const [layout, setLayout] = useState(defaults);
  const [warning, setWarning] = useState("");
  useEffect(() => {
    delete document.documentElement.dataset.simple;
    try { localStorage.removeItem("sv_display_simple"); } catch {}
    const next = { ...defaults };
    for (const key of Object.keys(choices) as LayoutKey[]) {
      try {
        const stored = localStorage.getItem("sv_display_" + key);
        if (stored && choices[key].includes(stored)) next[key] = stored;
      } catch {
        setWarning("Browser settings cannot be saved here.");
      }
      document.documentElement.dataset[key] = key === "theme" && path === "/" ? "light" : next[key];
    }
    setLayout(next);
  }, [path]);
  function choose(key: LayoutKey, value: string) {
    if (!choices[key].includes(value)) return;
    document.documentElement.dataset[key] = key === "theme" && path === "/" ? "light" : value;
    setLayout((previous) => ({ ...previous, [key]: value }));
    try {
      localStorage.setItem("sv_display_" + key, value);
    } catch {
      setWarning("Browser settings cannot be saved here.");
    }
  }
  return { layout, choose, warning };
}
