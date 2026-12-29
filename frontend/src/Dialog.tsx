import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";

interface DialogProps {
  title: string;
  onClose: () => void;
  children: React.ReactNode;
  /** Extra class on the dialog box, e.g. "dialog--sm" */
  className?: string;
}

/** Modal dialog. Closes on Escape or clicking the backdrop. */
export default function Dialog({ title, onClose, children, className }: DialogProps) {
  const boxRef = useRef<HTMLDivElement>(null);

  // Close on Escape
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  // Focus the dialog box when it mounts
  useEffect(() => {
    boxRef.current?.focus();
  }, []);

  return createPortal(
    <div
      className="dialog-backdrop"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      role="presentation"
    >
      <div
        ref={boxRef}
        className={["dialog-box", className].filter(Boolean).join(" ")}
        role="dialog"
        aria-modal="true"
        aria-labelledby="dialog-title"
        tabIndex={-1}
      >
        <h2 id="dialog-title" className="dialog-title">
          {title}
        </h2>
        {children}
      </div>
    </div>,
    document.body
  );
}
