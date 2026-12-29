import { useEffect, useState } from "react";
import { api } from "./api.ts";

interface ResetPasswordProps {
  onDone: () => void; // navigate to sign-in after success
}

export default function ResetPassword({ onDone }: ResetPasswordProps) {
  const [busy, setBusy]   = useState(false);
  const [done, setDone]   = useState(false);
  const [error, setError] = useState("");
  const [params, setParams] = useState<{ uid: string; token: string } | null>(null);

  useEffect(() => {
    const sp    = new URLSearchParams(window.location.search);
    const uid   = sp.get("uid")   ?? "";
    const token = sp.get("token") ?? "";
    if (!uid || !token) {
      setError("This reset link is missing required parameters. Please request a new one.");
    } else {
      setParams({ uid, token });
    }
  }, []);

  async function submit(e: React.FormEvent<HTMLFormElement>): Promise<void> {
    e.preventDefault();
    if (!params) return;
    const form = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>;
    if (!form.password) { setError("Enter a new password."); return; }
    if (form.password !== form.confirm) { setError("Passwords don't match."); return; }

    setBusy(true);
    setError("");
    try {
      await api("auth/password-reset/confirm/", "POST", {
        uidb64:   params.uid,
        token:    params.token,
        password: form.password,
      });
      setDone(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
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

        {done ? (
          <>
            <h1 className="auth-heading">Password updated</h1>
            <p className="auth-info">Your new password is set. You can sign in now.</p>
            <button className="btn-primary btn-full" onClick={onDone}>
              Sign in
            </button>
          </>
        ) : (
          <>
            <h1 className="auth-heading">Set a new password</h1>

            <form onSubmit={submit} noValidate>
              <div className="field">
                <label htmlFor="reset-password">New password</label>
                <input
                  id="reset-password"
                  name="password"
                  type="password"
                  autoComplete="new-password"
                  autoFocus
                  placeholder="At least 8 characters"
                  disabled={!params}
                />
                <span className="field-hint">At least 8 characters, not all numbers.</span>
              </div>
              <div className="field">
                <label htmlFor="reset-confirm">Confirm password</label>
                <input
                  id="reset-confirm"
                  name="confirm"
                  type="password"
                  autoComplete="new-password"
                  placeholder="Repeat your new password"
                  disabled={!params}
                />
              </div>

              {error && <p className="inline-error" role="alert">{error}</p>}

              <button
                type="submit"
                className="btn-primary btn-full"
                disabled={busy || !params}
              >
                {busy ? "Saving…" : "Set new password"}
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  );
}
