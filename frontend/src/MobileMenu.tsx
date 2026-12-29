import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import ThemeSwitch from "./ThemeSwitch.tsx";
import { ColorScheme } from "./useDarkMode.ts";

interface MobileMenuProps {
  onClose: () => void;
  onSignOut: (() => void) | null;
  scheme: ColorScheme;
  setScheme: (s: ColorScheme) => void;
}

function LogoutIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
      aria-hidden="true">
      <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
      <polyline points="16 17 21 12 16 7" />
      <line x1="21" y1="12" x2="9" y2="12" />
    </svg>
  );
}

export default function MobileMenu({ onClose, onSignOut, scheme, setScheme }: MobileMenuProps) {
  const panelRef = useRef<HTMLDivElement>(null);

  /* Close on Escape */
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  /* Close on browser Back without disturbing lists navigation */
  useEffect(() => {
    history.pushState({ drawerOpen: true }, "");

    function onPop(e: PopStateEvent) {
      const s = e.state as { drawerOpen?: boolean } | null;
      if (s?.drawerOpen) onClose();
    }
    window.addEventListener("popstate", onPop);
    return () => {
      window.removeEventListener("popstate", onPop);
      const s = history.state as { drawerOpen?: boolean } | null;
      if (s?.drawerOpen) history.back();
    };
  }, [onClose]);

  /* Lock page scroll while open */
  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = prev; };
  }, []);

  /* Focus panel on open */
  useEffect(() => { panelRef.current?.focus(); }, []);

  return createPortal(
    <div
      className="drawer-backdrop"
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
      role="presentation"
    >
      <div
        ref={panelRef}
        className="drawer-panel"
        role="dialog"
        aria-modal="true"
        aria-label="Menu"
        tabIndex={-1}
      >
        {/* Top: title + close */}
        <div className="drawer-header">
          <span className="drawer-title">Menu</span>
          <button
            className="drawer-close btn-ghost btn-sm btn-icon"
            onClick={onClose}
            aria-label="Close menu"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" strokeWidth="2.2" strokeLinecap="round"
              aria-hidden="true">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        {/* Body is empty — all actions are in footer */}
        <div className="drawer-body" />

        {/* Footer: Theme (label + full pill), divider, Sign out */}
        <div className="drawer-footer">
          <span className="drawer-footer-label">Theme</span>
          <ThemeSwitch scheme={scheme} setScheme={setScheme} full />

          {onSignOut && (
            <>
              <div className="drawer-footer-divider" />
              <button
                className="drawer-signout"
                onClick={() => { onSignOut(); onClose(); }}
              >
                <LogoutIcon />
                Sign out
              </button>
            </>
          )}
        </div>
      </div>
    </div>,
    document.body
  );
}
