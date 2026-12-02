import type { ProfileTab } from "../constants";

export interface VaultTab {
  id: ProfileTab;
  label: string;
  count: number;
}

export function VaultTabs({
  tabs,
  tab,
  onTabChange,
}: {
  tabs: VaultTab[];
  tab: ProfileTab;
  onTabChange: (tab: ProfileTab) => void;
}) {
  return (
    <div
      role="tablist"
      aria-label="Profile sections"
      data-testid="profile-tabs"
      className="relative flex shrink-0 gap-0.5 overflow-x-auto border-b border-line/70 px-1.5 pt-2 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
    >
      {tabs.map((t) => {
        const selected = tab === t.id;
        return (
          <button
            key={t.id}
            type="button"
            role="tab"
            id={`profile-tab-${t.id}`}
            aria-selected={selected}
            aria-controls={`profile-panel-${t.id}`}
            data-testid={`profile-tab-${t.id}`}
            tabIndex={selected ? 0 : -1}
            onClick={() => onTabChange(t.id)}
            onKeyDown={(e) => {
              const idx = tabs.findIndex((x) => x.id === tab);
              if (e.key === "ArrowRight") {
                e.preventDefault();
                onTabChange(tabs[(idx + 1) % tabs.length].id);
              } else if (e.key === "ArrowLeft") {
                e.preventDefault();
                onTabChange(tabs[(idx - 1 + tabs.length) % tabs.length].id);
              }
            }}
            className={`relative min-h-10 shrink-0 rounded-t-lg px-2 text-[10px] font-medium transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent sm:px-2.5 sm:text-[11px] ${
              selected ? "text-accent-strong" : "text-ink-soft hover:text-ink"
            }`}
          >
            {t.label}
            {t.id !== "resume" && (
              <span className="ml-1 text-ink-faint">{t.count}</span>
            )}
            {selected && (
              <span className="profile-tab-indicator absolute inset-x-1.5 bottom-0 h-0.5 rounded-full bg-accent" />
            )}
          </button>
        );
      })}
    </div>
  );
}
