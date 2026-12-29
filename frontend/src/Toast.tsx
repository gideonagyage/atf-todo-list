import { useEffect, useRef } from "react";

export interface ToastMessage {
  id: number;
  text: string;
  kind: "success" | "error";
}

interface ToastProps {
  messages: ToastMessage[];
  onDismiss: (id: number) => void;
}

const SUCCESS_DURATION = 4000; // ms — success toasts auto-dismiss
// Error toasts never auto-dismiss; they stay until the user closes them.

export default function Toast({ messages, onDismiss }: ToastProps) {
  // Keep a ref-map of timers so each message gets its own independent timer.
  const timers = useRef<Map<number, ReturnType<typeof setTimeout>>>(new Map());

  useEffect(() => {
    messages.forEach((m) => {
      if (m.kind !== "success") return;      // errors: no timer
      if (timers.current.has(m.id)) return;  // already scheduled

      const t = setTimeout(() => {
        onDismiss(m.id);
        timers.current.delete(m.id);
      }, SUCCESS_DURATION);
      timers.current.set(m.id, t);
    });

    // Clear timers for messages that have been dismissed already.
    timers.current.forEach((t, id) => {
      if (!messages.find((m) => m.id === id)) {
        clearTimeout(t);
        timers.current.delete(id);
      }
    });
  }, [messages, onDismiss]);

  // Clean up all timers on unmount.
  useEffect(() => {
    return () => {
      timers.current.forEach(clearTimeout);
    };
  }, []);

  if (messages.length === 0) return null;

  return (
    <div className="notice-stack" role="status" aria-live="polite" aria-atomic="false">
      {messages.map((m) => (
        <div key={m.id} className={`notice notice--${m.kind}`}>
          <span className="notice-icon" aria-hidden="true">
            {m.kind === "success" ? "✓" : "✕"}
          </span>
          <span className="notice-text">{m.text}</span>
          <button
            className="notice-close"
            onClick={() => onDismiss(m.id)}
            aria-label="Dismiss"
          >
            ✕
          </button>
        </div>
      ))}
    </div>
  );
}

let _next = 1;
export function makeToast(text: string, kind: ToastMessage["kind"]): ToastMessage {
  return { id: _next++, text, kind };
}
