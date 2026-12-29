import { useCallback, useEffect, useState } from "react";

export type ColorScheme = "light" | "dark" | "system";

const STORAGE_KEY = "color-scheme";

function applyScheme(scheme: ColorScheme): void {
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  const useDark = scheme === "dark" || (scheme === "system" && prefersDark);
  document.documentElement.classList.toggle("dark", useDark);
}

function readStored(): ColorScheme {
  const v = localStorage.getItem(STORAGE_KEY);
  if (v === "light" || v === "dark" || v === "system") return v;
  return "system";
}

export function useDarkMode(): [ColorScheme, (s: ColorScheme) => void] {
  const [scheme, setScheme] = useState<ColorScheme>(readStored);

  // Apply on mount and whenever scheme changes.
  useEffect(() => {
    applyScheme(scheme);
    if (scheme === "system") {
      localStorage.removeItem(STORAGE_KEY);
    } else {
      localStorage.setItem(STORAGE_KEY, scheme);
    }
  }, [scheme]);

  // When in "system" mode, follow OS changes at runtime.
  useEffect(() => {
    if (scheme !== "system") return;
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const handler = () => applyScheme("system");
    mq.addEventListener("change", handler);
    return () => mq.removeEventListener("change", handler);
  }, [scheme]);

  const setAndPersist = useCallback((s: ColorScheme) => {
    setScheme(s);
  }, []);

  return [scheme, setAndPersist];
}
