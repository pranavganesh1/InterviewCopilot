export function EmptyState({ title, body }: { title: string; body: string }) {
  return (
    <div className="flex flex-col items-center rounded-2xl border border-dashed border-line bg-accent-soft/30 px-4 py-8 text-center">
      <svg viewBox="0 0 48 48" className="mb-3 h-12 w-12 text-accent-fg/50" aria-hidden>
        <rect x="8" y="12" width="32" height="24" rx="4" fill="currentColor" opacity="0.15" />
        <path
          d="M16 24h16M16 28h10"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
        />
      </svg>
      <p className="text-sm font-medium text-ink">{title}</p>
      <p className="mt-1 text-xs text-ink-soft">{body}</p>
    </div>
  );
}
