import { useId } from "react";

// Nested loops echo the voice mark without a canvas or animation loop.
export default function Imprint() {
  const id = useId();
  return (
    <svg aria-hidden="true" className="imprint" viewBox="-300 -270 600 540" fill="none">
      <defs>
        <linearGradient id={id} x1=".1" y1="0" x2=".82" y2="1">
          <stop stopColor="#00879a"/>
          <stop offset=".45" stopColor="#137db8"/>
          <stop offset=".82" stopColor="#2753ab"/>
          <stop offset="1" stopColor="#809adb"/>
        </linearGradient>
      </defs>
      <g stroke={`url(#${id})`} strokeWidth="1.5">
        {Array.from({length:88}, (_,i) => (
          <ellipse key={i} transform={`rotate(${i*2.1-90})`}
            rx={202 - i*.7} ry={100 + i*.68} cx={35-i*.85} cy={-42+i*.8}
            opacity={.52 + i*.005} />
        ))}
      </g>
    </svg>
  );
}
