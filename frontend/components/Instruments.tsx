import { useId } from "react";

// A continuous pen stroke. Its tails turn into the signal on the writer link.
export function WrittenWave() {
  const id = useId();
  return <svg aria-hidden="true" className="written-wave" fill="none" viewBox="0 0 600 240">
    <defs>
      <linearGradient id={id} x2="1" y2=".3">
        <stop stopColor="#008578"/><stop offset=".52" stopColor="#0079ed"/><stop offset="1" stopColor="#573bea"/>
      </linearGradient>
    </defs>
    <path pathLength="1" stroke={"url(#"+id+")"} strokeLinecap="round" strokeLinejoin="round" strokeWidth="7"
      d="M4 156 C20 156 28 158 34 145 S46 134 50 156 S59 203 67 151 S76 93 82 152 Q88 180 100 166
        C166 95 199 12 168 36 C147 52 119 139 107 190
        C121 150 160 97 171 123 C178 139 144 186 174 185
        C199 184 251 123 232 119 C212 115 182 202 232 183
        C286 163 362 4 317 30 C293 44 238 224 293 180
        C354 131 416 2 375 30 C350 48 295 215 351 179
        L385 141 C417 92 371 126 372 162 C373 201 425 179 432 138
        C438 99 401 108 415 132 Q431 158 468 147
        C483 142 487 131 494 153 S507 200 513 155 S528 107 532 154 S547 178 552 157 Q556 145 564 153 T596 155"/>
  </svg>;
}

// Closed contour lines form a sound field. Playback state drives motion, never microphone data.
export function Speaker({ playing }: { playing: boolean }) {
  const id = useId();
  return <svg className="speaker" data-playing={playing} viewBox="-165 -165 330 330" aria-hidden="true" fill="none">
    <defs>
      <linearGradient id={id} x2=".88" y2=".83">
        <stop stopColor="#61ffda"/><stop offset=".52" stopColor="#4ec2ff"/><stop offset="1" stopColor="#878cff"/>
      </linearGradient>
    </defs>
    <g className="contours" stroke={"url(#"+id+")"} strokeWidth="1.25">
      {Array.from({length:52}, (_,i) => (
        <ellipse key={i} rx={138-i*.45} ry={63+i*.87} cx={i*.62-16} cy="0" transform={`rotate(${i*3.4-62})`}/>
      ))}
    </g>
    <g className="levels" stroke="currentColor" strokeWidth="4" strokeLinecap="round">
      {[9,22,44,28,15,26,12].map((h,i)=><path key={i} style={{animationDelay:-i*.12+"s"}} d={`M${i*9-27} ${-h/2}v${h}`}/>)}
    </g>
  </svg>;
}
