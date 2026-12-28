import { useId } from "react";

// Each vertical stroke is a column of the same dot matrix. Animate groups,
// so the marks can change shape without creating one DOM node per dot.
const bars = [1,3,5,3,7,11,15,11,7,3,5,9,13,9,5,3,1];
const wave = bars.map((h, i) =>
  <path key={i} d={`M${4+i*4} ${32-(h-1)*2}v${4*(h-1)+.1}`}
    style={{ animationDelay:i*31+"ms" }}/>
);

const tiles = Array.from({length:9},(_,i) => {
  const x = 10 + i%3*20;
  const y = 6 + Math.floor(i/3)*20;
  const block = [0,4,8,12].map(dy => `M${x} ${y+dy}h12.1`).join("");
  return <path key={i} d={block} style={{animationDelay:(i%3+Math.floor(i/3))*90+"ms"}}/>;
});

export default function ToolMark({ tool }: { tool: "mic" | "keys" | "grid" }) {
  const id = useId();
  return (
    <svg data-mark={tool} viewBox="0 0 72 64" aria-hidden="true" fill="none">
      <defs>
        <linearGradient id={id} gradientUnits="userSpaceOnUse" x1="0" y1="9" x2="72" y2="51">
          <stop stopColor="var(--mark-start)"/>
          <stop offset=".52" stopColor="var(--mark-mid)"/>
          <stop offset="1" stopColor="var(--mark-end)"/>
        </linearGradient>
      </defs>
      <g stroke={`url(#${id})`} strokeWidth="3.2" strokeLinecap="round" strokeDasharray=".01 3.99">
        {tool === "mic" && wave}
        {tool === "keys" && <>
          <path d="M4 12h40.1M4 16h40.1M4 20v4.1M8 20v4.1M40 20v4.1M44 20v4.1M20 20v28.1M24 20v28.1M28 20v28.1M12 48h24.1M12 52h24.1"/>
          <path data-caret="" d="M60 4v56.1M64 4v56.1"/>
        </>}
        {tool === "grid" && tiles}
      </g>
    </svg>
  );
}
