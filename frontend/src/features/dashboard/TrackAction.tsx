import { Link } from "react-router-dom";
import type { Track } from "../../lib/api";
import { useDashboard } from "./DashboardContext";

/** The API can request recovery for the brief or the concept graph. */
export default function TrackAction({
  track,
  compact = false,
}: {
  track: Track;
  compact?: boolean;
}) {
  const { a } = useDashboard();
  const style = compact
    ? "shrink-0 rounded-full bg-mint px-3 py-2 text-xs font-semibold text-accent-ink hover:bg-accent-soft"
    : "inline-flex items-center rounded-md bg-accent px-3.5 py-2 text-sm font-semibold text-white hover:bg-accent-strong";

  if (track.recovery === "add_key") {
    return (
      <Link to="/profile#ai-providers" data-testid="track-add-key" className={style}>
        {compact ? "Add a key" : "Add a key in Profile"}
      </Link>
    );
  }
  if (track.recovery === "retry") {
    return (
      <button
        type="button"
        className={style}
        disabled={a.reauthor.isPending}
        onClick={() => a.reauthor.mutate(track.id)}
      >
        {a.reauthor.isPending && a.reauthor.variables === track.id ? "Retrying…" : "Retry Brief"}
      </button>
    );
  }
  if (track.brief_status === "authoring") {
    return <span className="text-sm text-ink-soft">Preparing brief…</span>;
  }
  return (
    <button
      type="button"
      className={style}
      onClick={() => {
        a.setStartFocusWeak(false);
        a.setStartDefenseMode(false);
        a.setStartTrack(track);
      }}
    >
      {compact ? "Start" : "Start Interview"}
    </button>
  );
}
