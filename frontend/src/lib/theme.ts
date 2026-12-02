import { useSyncExternalStore } from "react";

/**
 * Theme preference: "system" follows `prefers-color-scheme`; "light"/"dark"
 * pin it. The resolved theme is applied as a `dark` class on <html>. The
 * inline script in index.html applies the same logic before React mounts so
 * the first paint is already in the right theme — keep the two in sync.
 */
export type ThemePreference = "system" | "light" | "dark";
export type ResolvedTheme = "light" | "dark";

export const THEME_STORAGE_KEY = "ic-theme";
export const THEME_ORDER: ThemePreference[] = ["system", "light", "dark"];

const DARK_QUERY = "(prefers-color-scheme: dark)";

function isPreference(value: unknown): value is ThemePreference {
  return value === "system" || value === "light" || value === "dark";
}

function readPreference(): ThemePreference {
  try {
    const stored = localStorage.getItem(THEME_STORAGE_KEY);
    return isPreference(stored) ? stored : "system";
  } catch {
    return "system";
  }
}

function systemPrefersDark(): boolean {
  return typeof window !== "undefined" && typeof window.matchMedia === "function"
    ? window.matchMedia(DARK_QUERY).matches
    : false;
}

function resolve(pref: ThemePreference): ResolvedTheme {
  if (pref === "system") return systemPrefersDark() ? "dark" : "light";
  return pref;
}

type Snapshot = { preference: ThemePreference; resolved: ResolvedTheme };

let snapshot: Snapshot = { preference: "system", resolved: "light" };
const listeners = new Set<() => void>();
let initialised = false;

function apply(pref: ThemePreference) {
  const resolved = resolve(pref);
  if (typeof document !== "undefined") {
    document.documentElement.classList.toggle("dark", resolved === "dark");
  }
  if (snapshot.preference !== pref || snapshot.resolved !== resolved) {
    snapshot = { preference: pref, resolved };
    listeners.forEach((l) => l());
  }
}

function init() {
  if (initialised || typeof window === "undefined") return;
  initialised = true;
  apply(readPreference());
  if (typeof window.matchMedia === "function") {
    window.matchMedia(DARK_QUERY).addEventListener("change", () => {
      if (snapshot.preference === "system") apply("system");
    });
  }
  // Another tab changed the preference.
  window.addEventListener("storage", (event) => {
    if (event.key === THEME_STORAGE_KEY) apply(readPreference());
  });
}

export function setThemePreference(pref: ThemePreference) {
  init();
  try {
    localStorage.setItem(THEME_STORAGE_KEY, pref);
  } catch {
    // Storage unavailable (private mode); still apply for this page view.
  }
  apply(pref);
}

function subscribe(listener: () => void) {
  init();
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function getSnapshot(): Snapshot {
  init();
  return snapshot;
}

const serverSnapshot: Snapshot = { preference: "system", resolved: "light" };

export function useTheme(): Snapshot & { setPreference: (pref: ThemePreference) => void } {
  const snap = useSyncExternalStore(subscribe, getSnapshot, () => serverSnapshot);
  return { ...snap, setPreference: setThemePreference };
}
