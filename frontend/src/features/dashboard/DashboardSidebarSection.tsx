import { Link } from "react-router-dom";
import UserAvatar from "../../components/UserAvatar";
import InterviewHistory from "./InterviewHistory";
import OpenSessionsPanel from "./OpenSessionsPanel";
import { useAuth } from "../../context/AuthContext";
import { useDashboard } from "./DashboardContext";
import type { Track } from "../../lib/api";

export default function DashboardSidebarSection() {
  const { user } = useAuth();
  const { a, d } = useDashboard();

  function openStartTrack(track: Track | undefined, weak: boolean, defense: boolean) {
    if (!track) return;
    a.setStartFocusWeak(weak);
    a.setStartDefenseMode(defense);
    a.setStartTrack(track);
  }

  return (
    <aside className="space-y-4">
      <div className="rounded-lg border border-line bg-white p-5 text-center">
        <div className="mx-auto w-fit">
          <UserAvatar
            name={user?.name}
            email={user?.email}
            pictureUrl={user?.picture_url}
            size="lg"
          />
        </div>
        <p className="mt-3 text-base font-semibold text-ink">
          {user?.name || "Your profile"}
        </p>
        <p className="mt-0.5 truncate text-sm text-ink-soft">
          {user?.professional_title || "Add a professional title"}
        </p>
        <Link
          to="/profile"
          className="mt-4 inline-flex rounded-md border border-line bg-accent-soft px-4 py-2 text-sm font-semibold text-accent-strong hover:bg-accent-soft"
        >
          Edit Profile
        </Link>
      </div>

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
        onPracticeWeak={() =>
          openStartTrack(
            d.trackList.find((t) => t.id === d.focusTrackId),
            true,
            false,
          )
        }
        onDefend={() =>
          openStartTrack(
            d.trackList.find((t) => t.id === d.focusTrackId),
            false,
            true,
          )
        }
        onFinish={(row) => {
          a.setFinishError(null);
          a.finishOpen.mutate(row);
        }}
      />

      <InterviewHistory
        loading={d.assessments.isLoading}
        isError={d.assessments.isError}
        errorMessage={d.assessmentsErrorMessage}
        recent={d.recent}
        onRetry={() => void d.assessments.refetch()}
      />
    </aside>
  );
}
