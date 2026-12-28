"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Account, AccountField } from "@/components/Account";
import { Icon } from "@/components/Brand";
import Link from "next/link";
import { api, setToken } from "@/lib/api";

export default function Register() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setErr("");
    try {
      const r = (await api.register(email, password, name)) as { access_token: string };
      setToken(r.access_token);
      router.push("/onboarding");
    } catch (ex) {
      setBusy(false);
      setErr(ex instanceof Error ? ex.message : "Registration failed");
    }
  }

  return (
    <Account register>
      <form onSubmit={submit} className="stack">
        <AccountField field="name" value={name} update={setName}/>
        <AccountField field="email" value={email} update={setEmail}/>
        <AccountField field="password" value={password} update={setPassword} register/>
        {err && <p role="alert" className="text-red-800 text-lg">{err}</p>}
        <button className="action" disabled={busy} type="submit">
          {busy ? "Creating account…" : "Create account"} <Icon name="arrow" />
        </button>
      </form>
      <p className="mt-4">Already have an account? <Link href="/login">Log in</Link></p>
    </Account>
  );
}
