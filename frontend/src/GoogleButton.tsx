import { useState } from "react";
import { api, ApiError } from "./api.ts";

interface GoogleButtonProps {
  label: string;
}

interface GoogleInitResponse {
  url: string;
}

export default function GoogleButton({ label }: GoogleButtonProps) {
  const [busy, setBusy]   = useState(false);
  const [error, setError] = useState("");

  async function handleClick(): Promise<void> {
    setBusy(true);
    setError("");
    try {
      const data = await api<GoogleInitResponse>("auth/google/");
      // Full browser redirect to Google — the callback will return to the app.
      window.location.href = data.url;
    } catch (e) {
      setBusy(false);
      if (e instanceof ApiError && e.status === 503) {
        setError("Google sign-in is not available right now.");
      } else {
        setError("Something went wrong. Please try again.");
      }
    }
  }

  return (
    <div className="google-btn-wrap">
      <button
        type="button"
        className="btn-google"
        onClick={handleClick}
        disabled={busy}
        aria-label={label}
      >
        {/* Google "G" logo SVG */}
        <svg
          width="18" height="18" viewBox="0 0 48 48"
          aria-hidden="true" focusable="false"
        >
          <path fill="#EA4335"
            d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0
               14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/>
          <path fill="#4285F4"
            d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94
               c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/>
          <path fill="#FBBC05"
            d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59
               l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/>
          <path fill="#34A853"
            d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6
               c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91
               l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/>
          <path fill="none" d="M0 0h48v48H0z"/>
        </svg>
        {busy ? "Redirecting…" : label}
      </button>
      {error && <p className="inline-error" role="alert">{error}</p>}
    </div>
  );
}
