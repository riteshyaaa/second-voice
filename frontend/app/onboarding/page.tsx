"use client";
import Link from "next/link";
import RequireAuth from "@/components/RequireAuth";
import Strands from "@/components/Strands";
import Guide from "@/components/Guide";

export default function Onboarding() {
  return (
    <RequireAuth>
      <div className="shell stack welcome">
        <div className="welcome-mast">
          <Strands fold={1}/>
          <h1>Welcome to <br/>Second <em>Voice</em></h1>
          <div className="actions">
            <Link className="action rounded-xl" href="/communicate">
              Skip to communication
            </Link>
            <Link href="/board">Communication board</Link>
          </div>
        </div>
        <Guide />
        <p>Open Help to return to this guide. You can change your preferences at any time.</p>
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
