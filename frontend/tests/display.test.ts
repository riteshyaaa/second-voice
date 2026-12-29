import { it, expect, vi, afterEach } from "vitest";
import { readFileSync } from "node:fs";
import { applyDisplay } from "../lib/display";

afterEach(() => {
  vi.unstubAllGlobals();
});

it("bounds account scale and ignores nonboolean settings", () => {
  const setProperty = vi.fn(),
    toggle = vi.fn();
  vi.stubGlobal("document", { documentElement: { style: { setProperty }, classList: { toggle } } });
  applyDisplay({ font_scale: 50, high_contrast: "false", reduced_motion: true });
  expect(setProperty).toHaveBeenCalledWith("--font-scale", "2");
  expect(toggle).toHaveBeenCalledWith("high-contrast", false);
  expect(toggle).toHaveBeenCalledWith("reduced-motion", true);
  expect(toggle).toHaveBeenCalledWith("scaled-text", true);
  applyDisplay({});
  expect(toggle).toHaveBeenCalledWith("scaled-text", false);
  expect(setProperty).toHaveBeenLastCalledWith("--font-scale", "1");
});

const css = readFileSync("app/globals.css", "utf8");
function palette(selector: string) {
  const block = css.split(selector + " {")[1].split("}")[0];
  return Object.fromEntries(
    [...block.matchAll(/--sv-([a-z-]+): ([0-9 ]+);/g)].map(([, key, rgb]) => {
      const [r, g, b] = rgb
        .split(" ")
        .map((n) => Number(n) / 255)
        .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
      return [key, 0.2126 * r + 0.7152 * g + 0.0722 * b];
    }),
  );
}
const workspace = ":where(:not(.high-contrast):has(> body > .workspace))";
for (const selector of [":root", ':root[data-theme="dark"]' + workspace, ':root[data-theme="system"]' + workspace, ":root.high-contrast"]) {
  it("checks solid text, button, focus and field contrast in " + selector, () => {
    const colors = { ...palette(":root"), ...palette(selector) };
    function contrast(a: string, b: string) {
      return (Math.max(colors[a], colors[b]) + 0.05) / (Math.min(colors[a], colors[b]) + 0.05);
    }
    for (const background of ["surface", "surface-container", "surface-container-lowest", "surface-container-high", "surface-container-highest"]) {
      for (const text of ["primary", "on-surface", "on-surface-variant", "error"])
        expect(contrast(background, text), background + " " + text).toBeGreaterThanOrEqual(4.5);
      expect(contrast(background, "outline")).toBeGreaterThanOrEqual(3);
    }
    expect(contrast("primary", "on-primary")).toBeGreaterThanOrEqual(4.5);
  });
}
