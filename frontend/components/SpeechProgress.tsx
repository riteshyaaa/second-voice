"use client";

import { useEffect, useLayoutEffect, useRef } from "react";
import { Icon } from "./Brand";

// A waiting animation, independent of microphone input and processing time.
const rays = Array.from({ length: 144 }, (_, index) => {
  const degrees = index * 2.5;
  return {
    angle: degrees * Math.PI / 180,
    rotation: `rotate(${degrees})`,
    color: `hsl(${(degrees + 266) % 360} 100% 67%)`,
  };
});

function radius(angle: number, t: number) {
  const swell = Math.sin(5 * angle + 2.7 * t + Math.sin(3 * angle - t));
  const ripple = Math.cos(11 * angle - 3.5 * t) + Math.sin(17 * angle + 4 * t);
  return 132 + 15 * swell + 7 * ripple + 5 * Math.sin(39 * angle + 6 * t);
}

export default function SpeechProgress({ step, onStop }: { step: string; onStop: () => void }) {
  const spectrum = useRef<SVGSVGElement>(null);
  const stop = useRef<HTMLButtonElement>(null);

  useLayoutEffect(() => {
    const button = stop.current!;
    button.focus({ preventScroll: true });
    button.parentElement?.scrollIntoView({ block: "nearest", behavior: "instant" });
  }, []);

  useEffect(() => {
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !event.defaultPrevented && !event.isComposing) onStop();
    };
    document.addEventListener("keydown", escape);
    return () => document.removeEventListener("keydown", escape);
  }, [onStop]);

  useEffect(() => {
    const svg = spectrum.current!;
    const bars = svg.querySelectorAll("line");
    const reduce = matchMedia("(prefers-reduced-motion: reduce)");
    const root = document.documentElement;
    let visible = false;
    let frame = 0;
    let last = 0;
    function animate(now: number) {
      if (now - last >= 32) {
        last = now;
        bars.forEach((bar, i) => bar.setAttribute("y2", (-radius(rays[i].angle, now / 1000)).toFixed(1)));
      }
      frame = requestAnimationFrame(animate);
    }
    function sync() {
      cancelAnimationFrame(frame);
      if (visible && !reduce.matches && !root.classList.contains("reduced-motion"))
        frame = requestAnimationFrame(animate);
    }
    const observer = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      sync();
    });
    const preferences = new MutationObserver(sync);
    preferences.observe(root, { attributes: true, attributeFilter: ["class"] });
    observer.observe(svg);
    reduce.addEventListener("change", sync);
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      preferences.disconnect();
      reduce.removeEventListener("change", sync);
    };
  }, []);

  return (
    <section className="speech-progress" aria-labelledby="speech-step">
      {["left", "right"].map(side => (
        <svg key={side} className={`spectrum-tail ${side}`} viewBox="0 0 400 160" preserveAspectRatio="none" aria-hidden="true">
          {Array.from({ length: 9 }, (_, i) => (
            <path key={i} fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round"
              strokeDasharray="0.1 6" opacity={1 - i * .09}
              d={`M-10 80 Q50 ${52 + i * 5} 98 80 T183 80 C248 ${-4 + i * 12} 257 ${178 - i * 9} 320 80 S381 70 410 80`} />
          ))}
        </svg>
      ))}
      <div className="spectrum-core">
        <svg ref={spectrum} className="spectrum" viewBox="-175 -175 350 350" aria-hidden="true"
          strokeWidth="3.4" strokeLinecap="round" strokeDasharray="0.1 5.4">
          {rays.map(({ angle, rotation, color }) => (
            <line key={rotation} transform={rotation} stroke={color} y1="-97" y2={-radius(angle, 0)} />
          ))}
        </svg>
        <p id="speech-step" role="status" aria-atomic="true">{step}…</p>
        <button ref={stop} type="button" onClick={onStop}><Icon name="stop" /> Stop waiting</button>
      </div>
    </section>
  );
}
