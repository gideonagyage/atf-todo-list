import { useCallback, useEffect, useState } from "react";
import { api } from "./api.ts";
import AuthForm from "./AuthForm.tsx";
import Lists from "./Lists.tsx";
import Toast, { makeToast, ToastMessage } from "./Toast.tsx";

interface MeResponse {
  email: string | null;
}

export default function App() {
  const [email, setEmail] = useState<string | null | undefined>(undefined);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const dismissToast = useCallback((id: number) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const addToast = useCallback((text: string, kind: ToastMessage["kind"]) => {
    setToasts((prev) => [...prev, makeToast(text, kind)]);
  }, []);

  const check = useCallback((): void => {
    api<MeResponse>("auth/me/")
      .then((d) => setEmail(d.email ?? null))
      .catch(() => addToast("Cannot reach the server. Refresh to try again.", "error"));
  }, [addToast]);

  useEffect(() => {
    check();
  }, [check]);

  async function logout(): Promise<void> {
    try {
      await api("auth/logout/", "POST");
      setEmail(null);
      check();
    } catch (e) {
      addToast(e instanceof Error ? e.message : "Logout failed.", "error");
    }
  }

  return (
    <div className="app-shell">
      {/* ---- Sticky header ---- */}
      <header className="app-header">
        <span className="app-logo">
          <svg width="22" height="22" viewBox="0 0 22 22" fill="none" aria-hidden="true">
            <rect width="22" height="22" rx="6" fill="#4f6ef7" />
            <path d="M6 11.5l3.5 3.5 6.5-7" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          StepUp Lists
        </span>
        {email && (
          <button className="btn-ghost btn-sm" onClick={logout}>
            Sign out
          </button>
        )}
      </header>

      {/* ---- Notice bar — below header, above content, never covers header ---- */}
      <Toast messages={toasts} onDismiss={dismissToast} />

      {/* ---- Page content ---- */}
      <main className="app-main">
        {email === undefined && (
          <p className="loading-hint">Loading…</p>
        )}
        {email === null && (
          <AuthForm onDone={setEmail} addToast={addToast} />
        )}
        {email && (
          <Lists key={email} onSignedOut={() => setEmail(null)} addToast={addToast} />
        )}
      </main>
    </div>
  );
}
