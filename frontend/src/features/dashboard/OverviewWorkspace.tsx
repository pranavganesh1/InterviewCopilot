import { Link } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import DashboardProgressChart from "../../components/DashboardProgressChart";
import { DeepDivePrompt } from "../onboarding-deep-dive";
import { RevisionDueCard } from "../revision/RevisionDueCard";
import InterviewHistory from "./InterviewHistory";
import OpenSessionsPanel from "./OpenSessionsPanel";
import { useDashboard } from "./DashboardContext";
import type { Track } from "../../lib/api";

function brief(text: string) {
  if (/interview|feedback|weakness|report/i.test(text)) {
    return "Recommended from interview feedback.";
  }
  if (/claim|resume|unverified/i.test(text)) return "From your profile.";
  return text.length > 96 ? `${text.slice(0, 93)}…` : text;
}

function Metric({
  label,
  value,
  hint,
}: {
  label: string;
  value: string;
  hint?: string;
}) {
  return (
    <div className="rounded-lg border border-line bg-surface px-3 py-3">
      <p className="text-xl font-semibold tabular-nums text-ink">{value}</p>
      <p className="mt-0.5 text-xs text-ink-soft">{label}</p>
      {hint && <p className="mt-1 text-[11px] text-ink-faint">{hint}</p>}
    </div>
  );
}

export default function OverviewWorkspace() {
  const { user } = useAuth();
  const { a, d } = useDashboard();
  const first = user?.name?.trim().split(/\s+/)[0];
  const startTrack = d.trackList.find((t) => !t.archived) ?? null;
  const recentTracks = d.trackList.filter((t) => !t.archived).slice(0, 3);
  const continueHref = d.openList[0]
    ? `/tracks/${d.openList[0].track_id}/interview/${d.openList[0].session_id}`
    : "/tracks";

  function openStart(track: Track) {
    a.setStartFocusWeak(false);
    a.setStartDefenseMode(false);
    a.setStartTrack(track);
  }

  return (
    <div className="space-y-4">
      <DeepDivePrompt />
      <RevisionDueCard />

      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-ink">
            {first ? `Hello, ${first}` : "Your preparation workspace"}
          </h1>
          <p className="mt-1 text-sm text-ink-soft">
            {d.targetRole ? d.targetRole : "Build your skills. Prepare with confidence."}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={!startTrack || d.tracks.isLoading}
            onClick={() => startTrack && openStart(startTrack)}
            className="inline-flex h-9 items-center rounded-full bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:opacity-50"
          >
            Start Interview
          </button>
          <Link
            to={continueHref}
            className="inline-flex h-9 items-center rounded-full border border-accent px-4 text-sm font-semibold text-accent-ink hover:bg-mint"
          >
            Continue a Track
          </Link>
          <Link
            to="/onboarding"
            className="inline-flex h-9 items-center rounded-full border border-line px-4 text-sm font-semibold text-ink hover:bg-page"
          >
            Edit Profile
          </Link>
        </div>
      </div>

      {d.career.isError && (
        <div
          role="alert"
          data-testid="career-intelligence-error"
          className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-900"
        >
          <p>
            {d.career.error instanceof Error
              ? d.career.error.message
              : "Could not load career readiness."}
          </p>
          <button
            type="button"
            onClick={() => void d.career.refetch()}
            className="mt-1 text-sm font-semibold underline"
          >
            Retry
          </button>
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Metric label="Interviews" value={String(d.interviewsTaken)} />
        <Metric label="Tracks" value={String(d.activeTrackCount)} />
        <Metric
          label="Average score"
          value={d.avgScore == null ? "—" : `${Math.round(d.avgScore)}%`}
          hint={d.avgScore == null ? "Not assessed" : undefined}
        />
        <Metric
          label="Evidence index"
          value={d.readinessScore == null ? "—" : `${Math.round(d.readinessScore)}`}
          hint={
            d.readinessLevel
              ? d.readinessLevelLabel[d.readinessLevel] || d.readinessLevel
              : "Not assessed"
          }
        />
      </div>

      {d.primaryNext && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-highlight/60 bg-accent-soft px-4 py-3">
          <div className="min-w-0">
            <p className="text-xs font-semibold text-accent-ink">Recommended next step</p>
            <p className="text-sm font-semibold text-ink">{d.primaryNext.title}</p>
            {d.primaryNext.reason && (
              <p className="text-xs text-ink-soft" title={d.primaryNext.reason}>
                {brief(d.primaryNext.reason)}
              </p>
            )}
          </div>
          {d.review?.next_action ? (
            <button
              type="button"
              disabled={a.reviewBusy}
              onClick={() => a.handleNextAction(d.review!.next_action!)}
              className="inline-flex h-8 items-center rounded-full bg-highlight px-3 text-xs font-semibold text-ink hover:brightness-95 disabled:opacity-50"
            >
              {d.primaryNext.action_label || "Continue"}
            </button>
          ) : d.primaryNext.href ? (
            <Link
              to={d.primaryNext.href}
              className="inline-flex h-8 items-center rounded-full bg-highlight px-3 text-xs font-semibold text-ink"
            >
              {d.primaryNext.action_label || "Continue"}
            </Link>
          ) : null}
        </div>
      )}

      <OpenSessionsPanel
        avgScore={d.avgScore}
        assessments={d.interviewsTaken}
        inProgress={
          d.openSessions.isLoading ? "…" : d.openSessions.isError ? "—" : d.inProgressCount
        }
        activeTrackCount={d.activeTrackCount}
        weakAreas={d.weaknesses.isLoading ? "…" : d.weaknesses.data?.top_weak?.length ?? 0}
        weakConcepts={d.weaknesses.data?.top_weak?.slice(0, 3) ?? []}
        focusTrackId={d.focusTrackId}
        loading={d.openSessions.isLoading}
        isError={d.openSessions.isError}
        errorMessage={d.openSessionsErrorMessage}
        finishError={a.finishError}
        finishPending={a.finishOpen.isPending}
        finishingSessionId={a.finishOpen.variables?.session_id}
        sessions={d.openList}
        onRetry={() => void d.openSessions.refetch()}
        onPracticeWeak={() => {
          if (!startTrack) return;
          a.setStartFocusWeak(true);
          a.setStartDefenseMode(false);
          a.setStartTrack(startTrack);
        }}
        onDefend={() => {
          if (!startTrack) return;
          a.setStartFocusWeak(false);
          a.setStartDefenseMode(true);
          a.setStartTrack(startTrack);
        }}
        onFinish={(row) => {
          a.setFinishError(null);
          a.finishOpen.mutate(row);
        }}
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="rounded-lg border border-line bg-surface p-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-ink">Recent tracks</h2>
            <Link to="/tracks" className="text-xs font-semibold text-accent-fg hover:underline">
              View All
            </Link>
          </div>
          {recentTracks.length === 0 ? (
            <p className="mt-3 text-sm text-ink-faint">No tracks yet.</p>
          ) : (
            <ul className="mt-3 divide-y divide-line">
              {recentTracks.map((track) => {
                const stats = d.byTrack.get(track.id);
                return (
                  <li key={track.id} className="flex items-center justify-between gap-3 py-2">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-ink">{track.subject}</p>
                      <p className="text-xs text-ink-faint">
                        {stats?.attempts ?? 0} attempt{(stats?.attempts ?? 0) === 1 ? "" : "s"}
                        {stats?.best != null ? ` · Best ${Math.round(stats.best)}%` : ""}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => openStart(track)}
                      className="shrink-0 rounded-full bg-mint px-3 py-1 text-xs font-semibold text-accent-ink hover:bg-highlight"
                    >
                      {stats?.attempts ? "Resume" : "Start"}
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        <section className="rounded-lg border border-line bg-surface p-4">
          <h2 className="text-sm font-semibold text-ink">Performance trend</h2>
          <DashboardProgressChart
            points={d.chartPoints}
            emptyMessage={
              d.assessments.isLoading ? "Loading…" : "Complete interviews to see a trend."
            }
          />
        </section>
      </div>

      <InterviewHistory
        loading={d.assessments.isLoading}
        isError={d.assessments.isError}
        errorMessage={d.assessmentsErrorMessage}
        recent={d.recent.slice(0, 3)}
        onRetry={() => void d.assessments.refetch()}
        viewAllHref="/progress"
      />
    </div>
  );
}
