import { useCallback, useEffect, useState } from "react";
import { api } from "./api.ts";
import AuthForm from "./AuthForm.tsx";
import ForgotPassword from "./ForgotPassword.tsx";
import ResetPassword from "./ResetPassword.tsx";
import Lists from "./Lists.tsx";
import Toast, { makeToast, ToastMessage } from "./Toast.tsx";
import { useDarkMode } from "./useDarkMode.ts";
import MobileMenu from "./MobileMenu.tsx";
import { useIsMobile } from "./useIsMobile.ts";

interface MeResponse {
  email: string | null;
}

type AuthView = "login" | "forgot" | "reset";

/** Read the initial view from the URL path so /reset-password lands correctly. */
function initialAuthView(): AuthView {
  if (window.location.pathname === "/reset-password") return "reset";
  return "login";
}

export default function App() {
  const [email, setEmail] = useState<string | null | undefined>(undefined);
  const [authView, setAuthView] = useState<AuthView>(initialAuthView);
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

  useEffect(() => {
    // Handle errors redirected back from the Google callback.
    const sp = new URLSearchParams(window.location.search);
    const err = sp.get("google_error");
    if (err) {
      const messages: Record<string, string> = {
        invalid_state: "Sign-in failed: security check did not pass. Please try again.",
        access_denied: "Google sign-in was cancelled.",
        email_taken: "That Google account's email is already registered. Please sign in with your password.",
        email_not_verified: "Your Google account's email is not verified.",
        token_error: "Could not complete Google sign-in. Please try again.",
        userinfo_error: "Could not retrieve your Google profile. Please try again.",
      };
      addToast(messages[err] ?? "Google sign-in failed. Please try again.", "error");
      window.history.replaceState({}, "", "/");
    }
    check();
  }, [check, addToast]);

  async function logout(): Promise<void> {
    try {
      await api("auth/logout/", "POST");
      setEmail(null);
      setAuthView("login");
      check();
    } catch (e) {
      addToast(e instanceof Error ? e.message : "Logout failed.", "error");
    }
  }

  function handleResetDone(): void {
    // Clear the token from the URL so a refresh doesn't resubmit.
    window.history.replaceState({}, "", "/");
    setAuthView("login");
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
          {!isMobile && email && (
            <button className="btn-ghost btn-sm" onClick={logout}>
              Sign out
            </button>
          )}
          {isMobile && !!email && (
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

        {email === null && authView === "login" && (
          <AuthForm
            onDone={setEmail}
            addToast={addToast}
            onForgotPassword={() => setAuthView("forgot")}
          />
        )}

        {email === null && authView === "forgot" && (
          <ForgotPassword onBack={() => setAuthView("login")} />
        )}

        {authView === "reset" && (
          <ResetPassword onDone={handleResetDone} />
        )}

        {email && authView !== "reset" && (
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
