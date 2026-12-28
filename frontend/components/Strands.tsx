import { useId } from "react";

// A set of cubic curves sharing two crossing points. The folds vary by view.
// These are decorative lines, independent of audio and playback.
export default function Strands({ fold = 0 }: { fold?: number }) {
  const id = useId();
  return (
    <svg aria-hidden="true" className="strands" viewBox="0 0 1200 380" fill="none" preserveAspectRatio="none">
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2=".2">
          <stop stopColor="#28afa9"/>
          <stop offset=".26" stopColor="#83ffde"/>
          <stop offset=".53" stopColor="#12b9ff"/>
          <stop offset=".72" stopColor="#6289ff"/>
          <stop offset="1" stopColor="#c395ff"/>
        </linearGradient>
      </defs>
      <g stroke={`url(#${id})`} strokeWidth="1.1">
        {Array.from({length:50}, (_,i) => {
          const offset = Math.round(68 * Math.sin(i * .069 + fold));
          const rise = fold * 25;
          return <path key={i} opacity={.46 + i * .01} d={`M-5 ${200 + offset}
            C${125 - i} ${220 - i*6} ${135 + i*3} ${-85 + i*10 + rise} ${290 + i} ${145 + i*3}
            S${485 + i*2} ${345 - i*6 - rise} 600 ${185 - offset}
            S${786 - i} ${-104 + i*11 + rise} ${890 + i*2} ${180 + offset}
            S1120 ${402 - i*10} 1205 ${142 - offset}`} />;
        })}
      </g>
    </svg>
  );
}
