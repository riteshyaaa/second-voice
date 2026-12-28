"use client";
import { useState, type ReactNode } from "react";
import Imprint from "./Imprint";
import { Icon } from "./Brand";

export function Account({ register = false, children }: { register?: boolean; children: ReactNode }) {
  return (
    <div className="frame auth showcase">
      <div className="auth-form">
        <h1>{register ? <>Create an <em>account</em></> : "Log in"}</h1>
        {register && <p>Keep your favorite phrases and voice settings together.</p>}
        {children}
      </div>
      <div className="auth-art" aria-hidden="true">
        <Imprint />
      </div>
    </div>
  );
}

export function AccountField({ field, value, update, register = false }: {
  field: "name" | "email" | "password";
  value: string;
  update: (text: string) => void;
  register?: boolean;
}) {
  const [shown, setShown] = useState(false);
  const password = field === "password";
  const label = { name:"Name", email:"Email", password:"Password" }[field];
  return (
    <div className="account-field">
      <label htmlFor={field}>{label}
        {field === "name" && <span>Optional</span>}
        {password && register && <span id="length">8+ characters</span>}
      </label>
      <div>
        <Icon name={password ? "key" : field === "name" ? "person" : "email"}/>
        <input value={value} onChange={e => update(e.target.value)} aria-label={label} id={field}
          type={shown || field === "name" ? "text" : field}
          autoComplete={password ? register ? "new-password" : "current-password" : field}
          required={field !== "name"} minLength={password && register ? 8 : undefined}
          aria-describedby={password && register ? "length" : undefined} />
        {password && <button type="button" aria-label={shown ? "Hide characters" : "Show characters"}
          onClick={() => setShown(!shown)}>
          <Icon name={shown ? "hide" : "eye"}/>
        </button>}
      </div>
    </div>
  );
}
