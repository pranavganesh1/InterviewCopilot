import { useAuth } from "../../context/AuthContext";
import SectionHeader from "../../components/ui/SectionHeader";
import NewTrackForm from "./NewTrackForm";
import TrackCard from "./TrackCard";
import DashboardSidebarSection from "./DashboardSidebarSection";
import { TYPE_LABELS } from "./helpers";
import { useDashboard } from "./DashboardContext";
import type { SortKey } from "./helpers";

export default function DashboardTracks() {
  const { user } = useAuth();
  const { a, d } = useDashboard();

  return (
    <>
      <div id="tracks" className="flex flex-wrap items-start justify-between gap-3 scroll-mt-24">
        <SectionHeader
          title="Preparation tracks"
          subtitle="Each track has its own interviews, feedback, and progression."
        />
        <button
          type="button"
          onClick={() => a.setShowForm((v) => !v)}
          className="inline-flex items-center gap-1.5 rounded-xl bg-accent px-4 py-2.5 text-sm font-semibold text-white shadow-card hover:bg-accent-strong"
        >
          {a.showForm ? (
            "Cancel"
          ) : (
            <>
              <span className="text-base leading-none">+</span> New track
            </>
          )}
        </button>
      </div>

      {(user?.recommended_tracks?.length ?? 0) > 0 && (
        <div
          className="rounded-lg border border-accent/20 bg-accent-soft/40 p-4"
          data-testid="recommended-tracks"
        >
          <p className="text-sm font-semibold text-ink">Recommended for you</p>
          <p className="mt-0.5 text-xs text-ink-soft">
            Based on your onboarding preparation goals.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            {user!.recommended_tracks!.map((seed) => (
              <button
                key={`${seed.track_type}-${seed.subject}`}
                type="button"
                onClick={() => {
                  a.setShowForm(true);
                  a.setForm({
                    track_type: seed.track_type,
                    subject: seed.subject,
                    company: "",
                    jd_text: "",
                  });
                }}
                className="rounded-md bg-surface px-3 py-2 text-left text-xs font-medium text-ink ring-1 ring-stone-200 hover:ring-accent"
              >
                <span className="block text-[10px] uppercase tracking-wide text-ink-faint">
                  {TYPE_LABELS[seed.track_type] ?? seed.track_type}
                </span>
                {seed.subject}
              </button>
            ))}
          </div>
        </div>
      )}

      {a.showForm && (
        <NewTrackForm
          form={a.form}
          subjectError={a.subjectError}
          companyError={a.companyError}
          jdError={a.jdError}
          formReady={a.formReady}
          pending={a.create.isPending}
          errorMessage={a.create.error instanceof Error ? a.create.error.message : null}
          onChange={(patch) => a.setForm((current) => ({ ...current, ...patch }))}
          onBlur={(field) => a.setTouched((current) => ({ ...current, [field]: true }))}
          onSubmit={() => {
            if (!a.formReady || a.create.isPending) return;
            a.create.mutate();
          }}
          onCancel={() => a.setShowForm(false)}
        />
      )}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_300px]">
        <div className="space-y-4">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <label className="relative min-w-0 flex-1">
              <span className="pointer-events-none absolute inset-y-0 left-3 grid place-items-center text-ink-faint">
                <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2">
                  <circle cx="11" cy="11" r="7" />
                  <path strokeLinecap="round" d="m20 20-3-3" />
                </svg>
              </span>
              <input
                value={a.search}
                onChange={(e) => a.setSearch(e.target.value)}
                placeholder="Search tracks (e.g., arrays, dp, system design…)"
                className="w-full rounded-md border border-line bg-surface py-2.5 pr-3 pl-10 text-sm outline-none ring-accent/20 focus:border-accent/40 focus:ring-2"
              />
            </label>
            <button
              type="button"
              aria-pressed={a.showDeleted}
              onClick={() => a.setShowDeleted((value) => !value)}
              className={`shrink-0 rounded-full border px-3 py-1.5 text-xs font-semibold ${
                a.showDeleted
                  ? "border-accent/40 bg-accent-soft text-accent-ink"
                  : "border-line bg-surface text-ink-soft"
              }`}
            >
              Show deleted
            </button>
            <select
              value={a.topicFilter}
              onChange={(e) => a.setTopicFilter(e.target.value)}
              className="rounded-md border border-line bg-surface px-3 py-2.5 text-sm text-ink-soft"
              aria-label="Filter by topic"
            >
              <option value="all">All Topics</option>
              {d.topicOptions.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            <select
              value={a.sortKey}
              onChange={(e) => a.setSortKey(e.target.value as SortKey)}
              className="rounded-md border border-line bg-surface px-3 py-2.5 text-sm text-ink-soft"
              aria-label="Sort tracks"
            >
              <option value="newest">Newest</option>
              <option value="oldest">Oldest</option>
              <option value="highest_score">Highest Score</option>
            </select>
          </div>

          {d.tracks.isLoading && <p className="text-sm text-ink-faint">Loading tracks…</p>}
          {d.tracks.error instanceof Error && (
            <p className="text-sm text-red-600">{d.tracks.error.message}</p>
          )}
          {!d.tracks.isLoading && d.filteredTracks.length === 0 && (
            <div className="rounded-lg border border-dashed border-line bg-surface/70 px-5 py-10 text-center">
              <p className="text-sm font-medium text-ink-soft">
                {d.trackList.length === 0
                  ? "No tracks yet — create your first one."
                  : "No tracks match your search."}
              </p>
            </div>
          )}

          <div className="space-y-3">
            {d.filteredTracks.map((t) => (
              <TrackCard
                key={t.id}
                track={t}
                stats={d.byTrack.get(t.id)}
                menuOpen={a.menuTrackId === t.id}
                leaving={a.leavingId === t.id}
                restorePending={a.restore.isPending}
                reauthorPending={a.reauthor.isPending}
                onOpenTrack={() => a.setStartTrack(t)}
                onStart={() => a.setStartTrack(t)}
                onRestore={() => a.restore.mutate(t.id)}
                onReauthor={() => a.reauthor.mutate(t.id)}
                onToggleMenu={() =>
                  a.setMenuTrackId((id) => (id === t.id ? null : t.id))
                }
                onCloseMenu={() => a.setMenuTrackId(null)}
                onDelete={(button) =>
                  a.setPendingDelete({
                    track: t,
                    attempts: d.byTrack.get(t.id)?.attempts ?? 0,
                    reports: d.byTrack.get(t.id)?.attempts ?? 0,
                    returnFocus: button,
                  })
                }
              />
            ))}
          </div>
        </div>

        <DashboardSidebarSection />
      </div>
    </>
  );
}
