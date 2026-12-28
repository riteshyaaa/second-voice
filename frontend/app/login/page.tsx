"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Account, AccountField } from "@/components/Account";
import { Icon } from "@/components/Brand";
import { api, setToken } from "@/lib/api";

export default function Login() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => { if (location.search.includes("expired=1")) setErr("Your session expired. Log in again to continue."); }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setErr("");
    try {
      const r = (await api.login(email, password)) as { access_token: string };
      setToken(r.access_token);
      router.push("/communicate");
    } catch (ex) {
      setBusy(false);
      setErr(ex instanceof Error ? ex.message : "Login failed");
    }
  }

  return (
    <Account>
      <form onSubmit={submit} className="stack">
        <AccountField field="email" value={email} update={setEmail}/>
        <AccountField field="password" value={password} update={setPassword}/>
        {err && <p role="alert" className="text-red-800 text-lg">{err}</p>}
        <button className="action" disabled={busy} type="submit">
          {busy ? "Logging in…" : "Log in"} <Icon name="arrow" />
        </button>
      </form>
      <p className="mt-4">
        New here? <Link className="underline" href="/register">Create an account</Link>
      </p>
    </Account>
  );
}
