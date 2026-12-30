import { useState } from "react";
import { api } from "./api.ts";
import { ToastMessage } from "./Toast.tsx";
import GoogleButton from "./GoogleButton.tsx";

interface AuthFormProps {
  onDone: (email: string) => void;
  addToast: (text: string, kind: ToastMessage["kind"]) => void;
  onForgotPassword: () => void;
}

interface AuthResponse {
  email: string;
}

type AuthMode = "login" | "signup";

export default function AuthForm({ onDone, addToast, onForgotPassword }: AuthFormProps) {
  const [mode, setMode] = useState<AuthMode>("login");
  const [error, setError] = useState<string>("");
  const [busy, setBusy] = useState<boolean>(false);

  async function submit(event: React.FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
    if (!form.email?.trim() || !form.password) {
      setError("Enter your email and password.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const data = await api<AuthResponse>(`auth/${mode}/`, "POST", form);
      addToast(mode === "signup" ? "Account created!" : "Welcome back!", "success");
      onDone(data.email);
    } catch (e) {
      setError(e instanceof Error ? e.message : "An error occurred.");
    } finally {
      setBusy(false);
    }
  }

  const isSignup = mode === "signup";

  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <div className="auth-brand">
          <svg width="32" height="32" viewBox="0 0 22 22" fill="none" aria-hidden="true">
            <rect width="22" height="22" rx="6" fill="#4f6ef7" />
            <path d="M6 11.5l3.5 3.5 6.5-7" stroke="#fff" strokeWidth="2.2"
              strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span>StepUp Lists</span>
        </div>

        <h1 className="auth-heading">
          {isSignup ? "Create your account" : "Welcome back"}
        </h1>

        <form onSubmit={submit} noValidate>
          <div className="field">
            <label htmlFor="auth-email">Email</label>
            <input
              id="auth-email"
              name="email"
              type="email"
              autoComplete="email"
              autoFocus
              placeholder="you@example.com"
            />
          </div>
          <div className="field">
            <label htmlFor="auth-password">Password</label>
            <input
              id="auth-password"
              name="password"
              type="password"
              autoComplete={isSignup ? "new-password" : "current-password"}
              placeholder={isSignup ? "At least 8 characters" : "Your password"}
            />
            {isSignup && (
              <span className="field-hint">At least 8 characters, not all numbers.</span>
            )}
          </div>

          {error && (
            <p className="inline-error" role="alert">
              {error}
            </p>
          )}

          <button type="submit" className="btn-primary btn-full" disabled={busy}>
            {busy ? "Please wait…" : isSignup ? "Create account" : "Sign in"}
          </button>

          {!isSignup && (
            <p className="auth-forgot">
              <button type="button" className="btn-link" onClick={onForgotPassword}>
                Forgot password?
              </button>
            </p>
          )}
        </form>

        <div className="auth-divider">
          <span>or</span>
        </div>

        <GoogleButton label={isSignup ? "Sign up with Google" : "Continue with Google"} />

        <p className="auth-switch">
          {isSignup ? "Already have an account?" : "New here?"}{" "}
          <button
            type="button"
            className="btn-link"
            onClick={() => { setMode(isSignup ? "login" : "signup"); setError(""); }}
          >
            {isSignup ? "Sign in" : "Create account"}
          </button>
        </p>
      </div>
    </div>
  );
}
