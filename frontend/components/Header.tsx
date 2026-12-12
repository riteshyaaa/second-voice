"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { api, loggedIn, setToken } from "@/lib/api";
import { applyDisplay, useLayoutChoices } from "@/lib/display";
import { stopSpeech } from "@/lib/playback";

const routes = [
  ["/communicate", "Communicate"],
  ["/board", "Board"],
  ["/settings", "Settings"],
  ["/history", "History"],
  ["/vocabulary", "Vocabulary"],
  ["/learn", "Personalization"],
  ["/calibration", "Calibration"],
  ["/onboarding", "Help"],
];

export default function Header() {
  const path = usePathname();
  const [authed, setAuthed] = useState(false);
  useLayoutChoices();
  useEffect(() => {
    // Never resume a historical recording or restore a private DOM snapshot.
    try { sessionStorage.removeItem("sv_pending_audio"); } catch {}
    const hide = (event: PageTransitionEvent) => {
      stopSpeech();
      if (event.persisted) document.body.hidden = true;
    };
    const restore = (event: PageTransitionEvent) => {
      if (event.persisted) window.location.reload();
    };
    if (process.env.NODE_ENV === "production" && "serviceWorker" in navigator)
      void navigator.serviceWorker.register("/sw.js", {updateViaCache:"none"}).catch(() => {
        // The writing page reports setup failure and offers recovery.
      });
    window.addEventListener("pagehide", hide);
    window.addEventListener("pageshow", restore);
    return () => {
      window.removeEventListener("pagehide", hide);
      window.removeEventListener("pageshow", restore);
    };
  }, []);
  useEffect(() => {
    setAuthed(loggedIn());
    const title =
      routes.find(([href]) => path.startsWith(href))?.[1] ||
      (path === "/login" ? "Log in" : path === "/register" ? "Register" : "Overview");
    document.title = title + " · Second Voice";
  }, [path]);
  useEffect(() => {
    let current = true;
    if (authed)
      api
        .prefs()
        .then((p) => {
          if (current) applyDisplay(p);
        })
        .catch(() => {});
    else applyDisplay({});
    const changed = (event: StorageEvent) => {
      if (event.key === "sv_session" || event.key === null) window.location.reload();
    };
    window.addEventListener("storage", changed);
    return () => {
      current = false;
      window.removeEventListener("storage", changed);
    };
  }, [authed]);

  const links = routes.map(([href, label]) => (
    <Link
      key={href}
      aria-label={href === "/board" ? "Communication board" : undefined}
      href={href}
      aria-current={path.startsWith(href) ? "page" : undefined}
    >
      {label}
    </Link>
  ));
  return (
    <header className="bg-surface-container">
      <a className="skip" href="#main">
        Skip to content
      </a>
      <nav aria-label="Main" className="shell actions">
        <Link href="/" className="brand text-primary font-bold text-xl">
          Second Voice
        </Link>
        <a href="/write">Write offline</a>
        {authed ? (
          <>
            {links.slice(0, 3)}
            <details key={path}>
              <summary>More</summary>
              <div className="actions">
                {links.slice(3)}
                <button onClick={stopSpeech}>Stop speech audio</button>
                <button
                  onClick={async () => {
                    stopSpeech();
                    try { await api.logout(); }
                    catch { window.alert("Local sign-out only. Server sign-out could not be verified."); }
                    setToken(null);
                    window.location.replace("/");
                  }}
                >
                  Log out
                </button>
              </div>
            </details>
          </>
        ) : (
          <>
            <Link href="/login">Log in</Link>
            <Link href="/register">Create account</Link>
          </>
        )}
      </nav>
    </header>
  );
}
