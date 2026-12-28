import { symbols } from "./Phosphor";
import Link from "next/link";

export function Brand() {
  return (
    <Link className="brand" href="/">
      <svg width="42" height="40" viewBox="-3 0 48 40" fill="none" aria-hidden="true">
        <g stroke="currentColor" strokeWidth="3.85" strokeLinecap="round" transform="translate(4 0) skewX(-10)">
          {[7,18,30,21,12,23,32,17].map((h,i) => (
            <path key={i} d={`M${2+i*5.4} ${20-h/2}v${h}`} style={{animationDelay:i*44+"ms"}}/>
          ))}
        </g>
      </svg>
      <span>Second <em>Voice</em></span>
    </Link>
  );
}

const marks = {
  pause: <path strokeWidth="4" d="M8 5v14M16 5v14" />,
  northeast: <path d="M5 19 19 5M6 5h13v13" />,
  wave: <>{[4,12,20,6,14,4].map((h,i)=><path key={i} d={`M${2+4*i} ${12-h/2}v${h}`} style={{animationDelay:i*46+"ms"}}/>)}</>,
  play: <path d="M6 4.8a1 1 0 0 1 1.5-.86l12 7.2a1 1 0 0 1 0 1.72l-12 7.2A1 1 0 0 1 6 19.2Z" fill="currentColor" stroke="none" />,
  menu: <><path d="M3 6h18"/><path d="M3 12h18"/><path d="M3 18h18"/></>,
  stop: <rect x="5" y="5" width="14" height="14" fill="currentColor" rx="2" />,
};
export type IconName = keyof typeof marks | keyof typeof symbols;

export function Icon({ name }: { name: IconName }) {
  if (name in symbols) {
    return <svg data-icon={name} width="22" height="22" viewBox="0 0 256 256" fill="currentColor" aria-hidden="true">
      {symbols[name as keyof typeof symbols]}
    </svg>;
  }
  return (
    <svg data-icon={name} width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {marks[name as keyof typeof marks]}
    </svg>
  );
}
