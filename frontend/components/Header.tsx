"use client";
import { Brand, Icon } from "./Brand";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import { api, loggedIn, setToken } from "@/lib/api";
import { applyDisplay, useLayoutChoices } from "@/lib/display";
import { stopSpeech } from "@/lib/playback";

const routes = [
  ["/communicate", "Communicate", "mic"],
  ["/board", "Board", "grid"],
  ["/history", "History", "history"],
  ["/vocabulary", "Vocabulary", "book"],
  ["/learn", "Personalization", "person"],
  ["/calibration", "Calibration", "audio"],
  ["/settings", "Settings", "settings"],
  ["/onboarding", "Help", "help"],
] as const;
const sections = [
  ["how-it-works", "How it works", "book"],
  ["interactive-demo", "Demo", "volume"],
  ["accessibility", "Accessibility", "access"],
] as const;

export default function Header() {
  const path = usePathname();
  const [authed, setAuthed] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const toggle = useRef<HTMLButtonElement>(null);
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
    setExpanded(false);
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

  const [current, setCurrent] = useState("overview");
  const nav = useRef<HTMLElement>(null);
  useEffect(() => {
    if (path !== "/") return;
    function updateSection() {
      let active: string = "overview";
      for (const [id] of sections) {
        const el = document.getElementById(id);
        if (el && el.getBoundingClientRect().top <= innerHeight * .35) active = id;
      }
      if (innerHeight + scrollY >= document.documentElement.scrollHeight - 2) active = "accessibility";
      setCurrent(active);
    }
    updateSection();
    window.addEventListener("scroll", updateSection, { passive:true });
    window.addEventListener("resize", updateSection);
    return () => {
      window.removeEventListener("scroll", updateSection);
      window.removeEventListener("resize", updateSection);
    };
  }, [path]);
  useEffect(() => {
    if (!expanded) return;
    const panel = nav.current?.closest<HTMLElement>(".workspace");
    if (panel && panel.scrollHeight > panel.clientHeight) panel.scrollTop = panel.scrollHeight;
    function dismiss(event: Event) {
      if (!nav.current?.contains(event.target as Node)) setExpanded(false);
    }
    document.addEventListener("pointerdown", dismiss);
    document.addEventListener("focusin", dismiss);
    return () => {
      document.removeEventListener("pointerdown", dismiss);
      document.removeEventListener("focusin", dismiss);
    };
  }, [expanded]);

  const workspace = authed && routes.some(([href]) => path.startsWith(href));
  const links = routes.map(([href, label, icon]) => (
    <Link
      key={href}
      aria-label={href === "/board" ? "Communication board" : undefined}
      href={href}
      aria-current={path.startsWith(href) ? "page" : undefined}
    >
      <Icon name={icon} />{label}
    </Link>
  ));
  const overview = sections.map(([id, label, icon]) => (
    <Link key={id} href={(authed ? "/?view=overview#" : "/#") + id} aria-current={path === "/" && current === id ? "location" : undefined}>
      <Icon name={icon} />{label}
    </Link>
  ));
  const account = authed ? (
    <Link className="join" href="/communicate">Workspace <Icon name="arrow" /></Link>
  ) : (
    <>
      <Link href="/login" aria-current={path === "/login" ? "page" : undefined}><Icon name="login"/>Log in</Link>
      <Link className="join" href="/register">Create account <Icon name="arrow" /></Link>
    </>
  );

  return (
    <header className={workspace ? "site-header workspace" : "site-header public-nav"}>
      <a className="skip" href="#main">Skip to content</a>
      <nav ref={nav} aria-label="Main" className="frame" onKeyDown={(event) => {
        if (event.key === "Escape" && expanded) {
          setExpanded(false);
          toggle.current?.focus();
        }
      }}>
        <Brand />
        {workspace ? (
          <div className="rail">
            <div>{links.slice(0,3)}</div>
            <div>{links.slice(3,6)}</div>
            <div>{links.slice(6)}</div>
          </div>
        ) : <div className="public-links sections">{overview}</div>}
        <a href="/write" className="write-link"><Icon name="pen" /><span>Write offline</span></a>
        {!workspace && <div className="public-links account">{account}</div>}
        <button ref={toggle} type="button" className={authed ? "more" : "mobile-menu"}
          aria-expanded={expanded} aria-controls="extra-links" onClick={() => setExpanded(!expanded)}>
          {authed ? <>More <Icon name="down" /></> : <><Icon name="menu" /><span>Menu</span></>}
        </button>
        <div id="extra-links" hidden={!expanded} className="menu-list"
          onClick={(event) => {
            if ((event.target as Element).closest("a")) setExpanded(false);
          }}>
          {!workspace && <div className="compact-public">{overview}{account}</div>}
          {authed && (
            <>
              <div className="compact-links">{links}</div>
              <button onClick={stopSpeech}><Icon name="stop" />Stop speech audio</button>
              <button onClick={async () => {
                stopSpeech();
                try { await api.logout(); }
                catch { window.alert("Local sign-out only. Server sign-out could not be verified."); }
                setToken(null);
                window.location.replace("/");
              }}><Icon name="logout" />Log out</button>
            </>
          )}
        </div>
      </nav>
    </header>
  );
}
