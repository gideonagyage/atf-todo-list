import { useCallback, useEffect, useState } from "react";
import { api } from "./api.ts";
import AuthForm from "./AuthForm.tsx";
import Lists from "./Lists.tsx";
import Toast, { makeToast, ToastMessage } from "./Toast.tsx";
import { useDarkMode } from "./useDarkMode.ts";
import MobileMenu from "./MobileMenu.tsx";
import { useIsMobile } from "./useIsMobile.ts";

interface MeResponse {
  email: string | null;
}

export default function App() {
  const [email, setEmail] = useState<string | null | undefined>(undefined);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);
  const [menuOpen, setMenuOpen] = useState(false);
  const [scheme, setScheme] = useDarkMode();
  const isMobile = useIsMobile();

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

  useEffect(() => { check(); }, [check]);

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
            <path d="M6 11.5l3.5 3.5 6.5-7" stroke="#fff" strokeWidth="2.2"
              strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          StepUp Lists
        </span>

        <div className="header-actions">
          {/* Desktop: sign-out only (theme switch lives in sidebar) */}
          {!isMobile && email && (
            <button className="btn-ghost btn-sm" onClick={logout}>
              Sign out
            </button>
          )}
          {/* Mobile: hamburger/menu button */}
          {isMobile && (
            <button
              className="btn-ghost btn-sm btn-icon"
              onClick={() => setMenuOpen(true)}
              aria-label="Open menu"
              aria-haspopup="dialog"
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none"
                stroke="currentColor" strokeWidth="2.2" strokeLinecap="round"
                aria-hidden="true">
                <line x1="3" y1="6" x2="21" y2="6" />
                <line x1="3" y1="12" x2="21" y2="12" />
                <line x1="3" y1="18" x2="21" y2="18" />
              </svg>
            </button>
          )}
        </div>
      </header>

      {/* ---- Notice bar ---- */}
      <Toast messages={toasts} onDismiss={dismissToast} />

      {/* ---- Page content ---- */}
      <main className="app-main">
        {email === undefined && <p className="loading-hint">Loading…</p>}
        {email === null && (
          <AuthForm onDone={setEmail} addToast={addToast} />
        )}
        {email && (
          <Lists
            key={email}
            onSignedOut={() => setEmail(null)}
            addToast={addToast}
            scheme={scheme}
            setScheme={setScheme}
            onSignOut={logout}
          />
        )}
      </main>

      {/* Mobile drawer */}
      {menuOpen && (
        <MobileMenu
          onClose={() => setMenuOpen(false)}
          onSignOut={email ? logout : null}
          scheme={scheme}
          setScheme={setScheme}
        />
      )}
    </div>
  );
}
