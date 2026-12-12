"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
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
  const router = useRouter();
  const [authed, setAuthed] = useState(false);
  useLayoutChoices();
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
      if (event.key === "sv_token" || event.key === null) window.location.reload();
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
        {authed ? (
          <>
            {links.slice(0, 3)}
            <details key={path}>
              <summary>More</summary>
              <div className="actions">
                {links.slice(3)}
                <button onClick={stopSpeech}>Stop speech audio</button>
                <button
                  onClick={() => {
                    setToken(null);
                    router.push("/");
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
