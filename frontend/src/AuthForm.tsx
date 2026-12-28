import { useState } from "react";
import { api } from "./api.ts";

interface AuthFormProps {
  onDone: (email: string) => void;
}

interface AuthResponse {
  email: string;
}

type AuthMode = "login" | "signup";

export default function AuthForm({ onDone }: AuthFormProps) {
  const [mode, setMode] = useState<AuthMode>("login");
  const [error, setError] = useState<string>("");
  const [busy, setBusy] = useState<boolean>(false);

  async function submit(event: React.FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
    if (!form.email.trim() || !form.password) return setError("Enter your email and password.");
    setBusy(true);
    setError("");
    try {
      const data = await api<AuthResponse>(`auth/${mode}/`, "POST", form);
      onDone(data.email);
    } catch (e) {
      setError(e instanceof Error ? e.message : "An error occurred.");
    } finally {
      setBusy(false);
    }
  }

  const signup = mode === "signup";
  return (
    <form className="card stack" onSubmit={submit} noValidate>
      <h2>{signup ? "Create your account" : "Welcome back"}</h2>
      <label>
        Email
        <input name="email" type="email" autoComplete="email" />
      </label>
      <label>
        Password
        <input
          name="password"
          type="password"
          autoComplete={signup ? "new-password" : "current-password"}
        />
      </label>
      {signup && <small>At least 8 characters, not all numbers.</small>}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button disabled={busy}>{busy ? "Please wait…" : signup ? "Sign up" : "Log in"}</button>
      <button
        type="button"
        className="quiet"
        onClick={() => {
          setMode(signup ? "login" : "signup");
          setError("");
        }}
      >
        {signup ? "I already have an account" : "New here? Create an account"}
      </button>
    </form>
  );
}
