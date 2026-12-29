"use client";

import dynamic from "next/dynamic";
import { usePathname } from "next/navigation";
import { createContext, useEffect, useState } from "react";
import { isPublicRoute } from "@/lib/auth";
import Header from "./Header";
import Footer from "./Footer";

const Workshop = dynamic(() => import("@/app/communicate/Workshop"), {
  loading: () => <p role="status">Opening Communicate...</p>,
});

export const WorkshopMic = createContext(false);

export default function WorkshopLayout({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const current = /^\/communicate\/(\d+)\/?$/.exec(path)?.[1];
  const [last, setLast] = useState<string>();
  const [capturing, setCapturing] = useState(false);
  const [signedOut, setSignedOut] = useState(false);
  const publicPage = isPublicRoute(path);

  useEffect(() => {
    if (publicPage) {
      setLast(undefined);
      setSignedOut(false);
    } else if (current) setLast(current);
  }, [current, publicPage]);

  useEffect(() => {
    if (publicPage) return;
    const clear = () => {
      setLast(undefined);
      setSignedOut(true);
    };
    window.addEventListener("sv-account-change", clear);
    window.addEventListener("pagehide", clear);
    return () => {
      window.removeEventListener("sv-account-change", clear);
      window.removeEventListener("pagehide", clear);
    };
  }, [publicPage]);

  const id = publicPage || signedOut ? undefined : current || last;
  const href = id ? `/communicate/${id}` : "/communicate";
  return (
    <WorkshopMic.Provider value={capturing}>
      <Header workshopHref={href} />
      <main id="main" tabIndex={-1} className="w-full bg-surface min-h-[calc(100vh-200px)]">
        {id && <Workshop key={id} sessionId={id} visible={!!current} onCapture={setCapturing} />}
        {children}
      </main>
      <Footer workshopHref={href} />
    </WorkshopMic.Provider>
  );
}
