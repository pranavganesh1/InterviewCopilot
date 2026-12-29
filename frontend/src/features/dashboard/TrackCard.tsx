import { Link } from "react-router-dom";
import TrackOptionsMenu from "../../components/TrackOptionsMenu";
import type { AssessmentSummary, Track } from "../../lib/api";
import { TYPE_LABELS, trackDescription } from "./helpers";
import TrackAction from "./TrackAction";

interface TrackStats {
  attempts: number;
  best: number | null;
  latest: AssessmentSummary | null;
}

interface Props {
  track: Track;
  stats?: TrackStats;
  menuOpen: boolean;
  leaving: boolean;
  restorePending: boolean;
  onOpenTrack: () => void;
  onRestore: () => void;
  onToggleMenu: () => void;
  onCloseMenu: () => void;
  onDelete: (button: HTMLElement) => void;
}

export default function TrackCard({
  track: t,
  stats,
  menuOpen,
  leaving,
  restorePending,
  onOpenTrack,
  onRestore,
  onToggleMenu,
  onCloseMenu,
  onDelete,
}: Props) {
  const attempts = stats?.attempts ?? 0;
  const best = stats?.best;
  const latest = stats?.latest;
  return (
    <article
      className={`rounded-lg border border-line bg-surface p-4 shadow-card sm:p-5 ${
        menuOpen ? "relative z-20" : "relative"
      } ${t.archived ? "opacity-60" : ""} ${leaving ? "track-card-leave" : ""}`}
    >
      <div className="flex flex-wrap items-start gap-4">
        <div className="grid h-12 w-12 shrink-0 place-items-center rounded-md bg-accent-soft text-accent-fg">
          <svg viewBox="0 0 24 24" className="h-6 w-6" fill="currentColor">
            <path d="M4 6h16v2H4V6Zm2 5h16v2H6v-2Zm-2 5h16v2H4v-2Z" />
          </svg>
        </div>
        <div className="min-w-0 flex-1 [overflow-wrap:anywhere]">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-md bg-accent-soft px-2 py-0.5 text-[11px] font-semibold text-accent-ink">
              {TYPE_LABELS[t.track_type] ?? t.track_type}
            </span>
            {t.status !== "active" && (
              <span className="text-[11px] text-ink-faint">{t.status}</span>
            )}
            {t.recovery === "add_key" && (
              <span
                data-testid="track-needs-key"
                className="rounded-md bg-amber-50 px-2 py-0.5 text-[11px] font-medium text-amber-700"
              >
                Needs a key
              </span>
            )}
            {t.brief_status === "failed" && (
              <span className="rounded-md bg-rose-50 px-2 py-0.5 text-[11px] font-medium text-rose-700">
                Brief failed
              </span>
            )}
          </div>
          <button
            type="button"
            disabled={t.archived || !!t.recovery || t.brief_status === "authoring"}
            onClick={onOpenTrack}
            className="mt-1 block max-w-full text-left text-lg font-semibold text-ink enabled:hover:text-accent-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
          >
            {t.subject}
          </button>
          <p className="mt-0.5 text-sm text-ink-soft">{trackDescription(t)}</p>
          <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-soft">
            <span>
              {attempts} Attempt{attempts === 1 ? "" : "s"}
            </span>
            <span>
              Best: {best != null ? `${best}%` : "—"}
            </span>
          </div>
        </div>
        <div className="flex w-full flex-wrap items-center gap-2 sm:ml-auto sm:w-auto sm:justify-end">
          {latest && (
            <Link
              to={`/tracks/${t.id}/report/${latest.session_id}`}
              className="rounded-md border border-line bg-accent-soft px-3.5 py-2 text-sm font-semibold text-accent-ink hover:bg-accent-soft"
            >
              View Report
            </Link>
          )}
          {t.archived ? (
            <button
              type="button"
              disabled={restorePending}
              onClick={onRestore}
              className="inline-flex items-center gap-1.5 rounded-md border border-line bg-surface px-3.5 py-2 text-sm font-semibold text-accent-ink hover:bg-accent-soft disabled:opacity-60"
            >
              Restore
            </button>
          ) : (
            <TrackAction track={t} />
          )}
          <TrackOptionsMenu
            trackId={t.id}
            open={menuOpen}
            latestReportTo={
              latest ? `/tracks/${t.id}/report/${latest.session_id}` : null
            }
            showDelete={!t.archived}
            onToggle={onToggleMenu}
            onClose={onCloseMenu}
            onDelete={onDelete}
          />
        </div>
      </div>
    </article>
  );
}
