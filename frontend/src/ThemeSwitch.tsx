import { useRef } from "react";
import { ColorScheme, useDarkMode } from "./useDarkMode.ts";

/* ------------------------------------------------------------------ */
/* SVG icons                                                            */
/* ------------------------------------------------------------------ */
function SunIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
      aria-hidden="true">
      <circle cx="12" cy="12" r="4" />
      <line x1="12" y1="2" x2="12" y2="5" />
      <line x1="12" y1="19" x2="12" y2="22" />
      <line x1="4.22" y1="4.22" x2="6.34" y2="6.34" />
      <line x1="17.66" y1="17.66" x2="19.78" y2="19.78" />
      <line x1="2" y1="12" x2="5" y2="12" />
      <line x1="19" y1="12" x2="22" y2="12" />
      <line x1="4.22" y1="19.78" x2="6.34" y2="17.66" />
      <line x1="17.66" y1="6.34" x2="19.78" y2="4.22" />
    </svg>
  );
}

function MoonIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
      aria-hidden="true">
      <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
    </svg>
  );
}

function MonitorIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
      aria-hidden="true">
      <rect x="2" y="3" width="20" height="14" rx="2" ry="2" />
      <line x1="8" y1="21" x2="16" y2="21" />
      <line x1="12" y1="17" x2="12" y2="21" />
    </svg>
  );
}

/* ------------------------------------------------------------------ */
/* Config                                                               */
/* ------------------------------------------------------------------ */
const OPTIONS: { value: ColorScheme; label: string; Icon: () => JSX.Element }[] = [
  { value: "light", label: "Light", Icon: SunIcon },
  { value: "dark", label: "Dark", Icon: MoonIcon },
  { value: "system", label: "System", Icon: MonitorIcon },
];

/* ------------------------------------------------------------------ */
/* Component                                                            */
/* ------------------------------------------------------------------ */
interface ThemeSwitchProps {
  /** Pass an external [scheme, setScheme] pair to share one hook instance. */
  scheme?: ColorScheme;
  setScheme?: (s: ColorScheme) => void;
  /** Stretches the pill to full container width with taller segments. */
  full?: boolean;
}

export default function ThemeSwitch({
  scheme: extScheme,
  setScheme: extSet,
  full = false,
}: ThemeSwitchProps) {
  const [localScheme, localSet] = useDarkMode();
  const scheme = extScheme ?? localScheme;
  const setScheme = extSet ?? localSet;

  const activeIdx = OPTIONS.findIndex((o) => o.value === scheme);
  const pillRef = useRef<HTMLDivElement>(null);

  function handleKey(e: React.KeyboardEvent, idx: number) {
    if (e.key === "ArrowRight") {
      e.preventDefault();
      const next = (idx + 1) % OPTIONS.length;
      setScheme(OPTIONS[next].value);
      pillRef.current?.querySelectorAll<HTMLButtonElement>("button")[next]?.focus();
    }
    if (e.key === "ArrowLeft") {
      e.preventDefault();
      const prev = (idx - 1 + OPTIONS.length) % OPTIONS.length;
      setScheme(OPTIONS[prev].value);
      pillRef.current?.querySelectorAll<HTMLButtonElement>("button")[prev]?.focus();
    }
  }

  return (
    <div
      ref={pillRef}
      className={`theme-switch${full ? " theme-switch--full" : ""}`}
      role="group"
      aria-label="Theme"
    >
      {/* Sliding highlight */}
      <span
        className="theme-switch-track"
        style={{ "--active-idx": activeIdx } as React.CSSProperties}
        aria-hidden="true"
      />
      {OPTIONS.map(({ value, label, Icon }, idx) => (
        <button
          key={value}
          type="button"
          className={`theme-switch-btn${scheme === value ? " theme-switch-btn--active" : ""}`}
          aria-label={label}
          aria-pressed={scheme === value}
          title={label}
          onClick={() => setScheme(value)}
          onKeyDown={(e) => handleKey(e, idx)}
        >
          <Icon />
        </button>
      ))}
    </div>
  );
}
