import { useState } from "react";
import { api } from "./api.ts";

interface ForgotPasswordProps {
  onBack: () => void;
}

export default function ForgotPassword({ onBack }: ForgotPasswordProps) {
  const [busy, setBusy]     = useState(false);
  const [sent, setSent]     = useState(false);
  const [error, setError]   = useState("");

  async function submit(e: React.FormEvent<HTMLFormElement>): Promise<void> {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>;
    if (!form.email?.trim()) { setError("Enter your email address."); return; }
    setBusy(true);
    setError("");
    try {
      await api("auth/password-reset/", "POST", { email: form.email.trim() });
      setSent(true);
    } catch {
      // Show the neutral message even on network errors to avoid confusion.
      setSent(true);
    } finally {
      setBusy(false);
    }
  }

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

        {sent ? (
          <>
            <h1 className="auth-heading">Check your inbox</h1>
            <p className="auth-info">
              If that email has an account, we've sent a reset link. It expires
              in 1 hour.
            </p>
            <button className="btn-primary btn-full" onClick={onBack}>
              Back to sign in
            </button>
          </>
        ) : (
          <>
            <h1 className="auth-heading">Forgot your password?</h1>
            <p className="auth-info">
              Enter your email and we'll send you a link to reset it.
            </p>

            <form onSubmit={submit} noValidate>
              <div className="field">
                <label htmlFor="forgot-email">Email</label>
                <input
                  id="forgot-email"
                  name="email"
                  type="email"
                  autoComplete="email"
                  autoFocus
                  placeholder="you@example.com"
                />
              </div>

              {error && <p className="inline-error" role="alert">{error}</p>}

              <button type="submit" className="btn-primary btn-full" disabled={busy}>
                {busy ? "Sending…" : "Send reset link"}
              </button>
            </form>

            <p className="auth-switch">
              <button type="button" className="btn-link" onClick={onBack}>
                ← Back to sign in
              </button>
            </p>
          </>
        )}
      </div>
    </div>
  );
}
