"use client";
import Link from "next/link";
import RequireAuth from "@/components/RequireAuth";
import Guide from "@/components/Guide";

export default function Onboarding() {
  return (
    <RequireAuth>
      <div className="shell stack">
        <h1>Welcome to Second Voice</h1>
        <div className="actions">
          <Link className="action rounded-xl" href="/communicate">
            Skip to communication
          </Link>
          <Link href="/board">Communication board</Link>
        </div>
        <Guide />
        <p>Return to this guide in More → Help. You can change these choices any time.</p>
        <div className="actions">
          <Link href="/settings">Display, language and script</Link>
          <Link href="/vocabulary">Add names and phrases</Link>
          <Link href="/learn">Personalization</Link>
          <Link href="/calibration">Optional calibration</Link>
          <Link href="/communicate">Start communicating</Link>
        </div>
      </div>
    </RequireAuth>
  );
}
