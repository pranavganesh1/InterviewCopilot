import { THEME_ORDER, useTheme, type ThemePreference } from "../lib/theme";

const LABELS: Record<ThemePreference, string> = {
  system: "System",
  light: "Light",
  dark: "Dark",
};

function ThemeIcon({ preference }: { preference: ThemePreference }) {
  const common = {
    viewBox: "0 0 20 20",
    className: "h-4 w-4",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.6,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true,
  };
  if (preference === "light") {
    return (
      <svg {...common}>
        <circle cx="10" cy="10" r="3.25" />
        <path d="M10 2.5v1.5M10 16v1.5M2.5 10H4M16 10h1.5M4.7 4.7l1.06 1.06M14.24 14.24l1.06 1.06M4.7 15.3l1.06-1.06M14.24 5.76l1.06-1.06" />
      </svg>
    );
  }
  if (preference === "dark") {
    return (
      <svg {...common}>
        <path d="M16.2 12.3A6.5 6.5 0 0 1 7.7 3.8a6.5 6.5 0 1 0 8.5 8.5Z" />
      </svg>
    );
  }
  return (
    <svg {...common}>
      <rect x="2.75" y="3.5" width="14.5" height="10" rx="1.5" />
      <path d="M7 16.5h6M10 13.5v3" />
    </svg>
  );
}

/**
 * Cycles the theme preference System → Light → Dark.
 * "icon": compact header button (sm and up). "menuitem": a row in the profile
 * menu, used on narrow screens where the header has no room for another icon.
 */
export default function ThemeToggle({
  variant = "icon",
  className = variant === "icon" ? "grid" : "",
}: {
  variant?: "icon" | "menuitem";
  className?: string;
}) {
  const { preference, setPreference } = useTheme();
  const next = THEME_ORDER[(THEME_ORDER.indexOf(preference) + 1) % THEME_ORDER.length];
  const label = `Theme: ${LABELS[preference]}. Switch to ${LABELS[next]}.`;

  if (variant === "menuitem") {
    return (
      <button
        type="button"
        role="menuitem"
        data-testid="theme-toggle-menuitem"
        data-theme-preference={preference}
        aria-label={label}
        onClick={() => setPreference(next)}
        className={`flex w-full items-center gap-2.5 px-3.5 py-2.5 text-left text-sm text-ink hover:bg-page ${className}`}
      >
        <ThemeIcon preference={preference} />
        Theme: {LABELS[preference]}
      </button>
    );
  }

  return (
    <button
      type="button"
      data-testid="theme-toggle"
      data-theme-preference={preference}
      aria-label={label}
      title={label}
      onClick={() => setPreference(next)}
      className={`${className} h-8 w-8 place-items-center rounded-full text-ink-soft transition hover:bg-page hover:text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent`}
    >
      <ThemeIcon preference={preference} />
    </button>
  );
}
