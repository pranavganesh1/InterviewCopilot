import { Link } from "react-router-dom";
import DashboardOverlays from "../features/dashboard/DashboardOverlays";
import DashboardTracks from "../features/dashboard/DashboardTracks";
import OpenSessionsPanel from "../features/dashboard/OpenSessionsPanel";
import { DashboardProvider, useDashboard } from "../features/dashboard/DashboardContext";

function TrackProgress() {
  const { a, d } = useDashboard();
  const startTrack = d.trackList.find((t) => !t.archived);
  return (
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
  );
}

export default function TracksPage() {
  return (
    <DashboardProvider>
      <DashboardTracks />
      <Link className="my-3 inline-block text-sm font-semibold text-[#166534] underline" to="/readiness#assess">Reassess a competency</Link>
      <div className="mt-4">
        <TrackProgress />
      </div>
      <DashboardOverlays />
    </DashboardProvider>
  );
}
