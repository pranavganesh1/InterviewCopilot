interface Props {
  mobilePane: "chat" | "profile";
  profilePercent: number;
  onSelect: (pane: "chat" | "profile") => void;
}

export default function MobilePaneSwitcher({ mobilePane, profilePercent, onSelect }: Props) {
  return (
    <div
      role="tablist"
      aria-label="Onboarding views"
      data-testid="mobile-pane-switcher"
      className="relative z-10 mb-2.5 flex shrink-0 gap-1 rounded-2xl border border-line/80 bg-surface/90 p-1 backdrop-blur-md lg:hidden"
    >
      <button
        type="button"
        role="tab"
        aria-selected={mobilePane === "chat"}
        data-testid="mobile-pane-chat"
        onClick={() => onSelect("chat")}
        className={`min-h-11 flex-1 rounded-xl text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent ${mobilePane === "chat"
          ? "bg-accent text-white shadow-card"
          : "text-ink-soft"
          }`}
      >
        Chat
      </button>
      <button
        type="button"
        role="tab"
        aria-selected={mobilePane === "profile"}
        data-testid="mobile-pane-profile"
        onClick={() => onSelect("profile")}
        className={`relative min-h-11 flex-1 rounded-xl text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent ${mobilePane === "profile"
          ? "bg-accent text-white shadow-card"
          : "text-ink-soft"
          }`}
      >
        Profile
        <span
          className={`ml-1.5 inline-flex h-5 min-w-5 items-center justify-center rounded-full px-1 text-[10px] font-semibold ${mobilePane === "profile"
            ? "bg-white/20 text-white"
            : "bg-accent-soft text-accent-strong"
            }`}
        >
          {profilePercent}%
        </span>
      </button>
    </div>
  );
}
