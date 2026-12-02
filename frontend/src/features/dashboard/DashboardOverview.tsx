import { useAuth } from "../../context/AuthContext";
import PreparationReviewPanel from "../../components/PreparationReviewPanel";
import CareerAnalysis from "./CareerAnalysis";
import CareerNextSteps from "./CareerNextSteps";
import CareerStats from "./CareerStats";
import type { Track } from "../../lib/api";
import { DeepDivePrompt } from "../onboarding-deep-dive";
import { RevisionDueCard } from "../revision/RevisionDueCard";
import { useDashboard } from "./DashboardContext";

/** Deep-dive prompt and revision-due card show for every user; the review and
 * career panels only once onboarding is complete. */
export default function DashboardOverview() {
  const { user } = useAuth();
  return (
    <>
      <DeepDivePrompt />
      <RevisionDueCard />
      {user?.onboarding_completed && <OnboardedOverview />}
    </>
  );
}

function OnboardedOverview() {
  const { user } = useAuth();
  const { a, d } = useDashboard();

  function openStartTrack(
    track: Track | undefined | null,
    weak: boolean,
    defense: boolean,
  ) {
    if (!track) return;
    a.setStartFocusWeak(weak);
    a.setStartDefenseMode(defense);
    a.setStartTrack(track);
  }

  if (!user?.onboarding_completed) return null;

  return (
    <>
      <PreparationReviewPanel
        review={d.review}
        userName={user.name}
        pending={a.reviewBusy}
        refreshPending={a.refreshReview.isPending}
        refreshError={a.refreshReviewError}
        onRefresh={() => {
          if (a.refreshReview.isPending) return;
          a.refreshReview.mutate();
        }}
        onSaveSummary={(summary) => a.saveReview.mutate({ summary })}
        onSetItemStatus={(itemId, status) =>
          a.saveReview.mutate({
            item_statuses: [
              {
                item_id: itemId,
                status,
                reason: "Confirmed by you from the dashboard.",
              },
            ],
          })
        }
        onNextAction={a.handleNextAction}
        onStartRecommended={(step) =>
          a.startRecommended.mutate(
            step
              ? { subject: step.subject, track_type: step.track_type }
              : undefined,
          )
        }
        onBrowseTracks={() => {
          a.setShowForm(true);
          window.scrollTo({ top: 0, behavior: "smooth" });
        }}
      />

      <section className="space-y-4" data-testid="career-intelligence">
        <CareerStats
          isError={d.career.isError}
          errorMessage={
            d.career.error instanceof Error
              ? d.career.error.message
              : "Could not load career readiness."
          }
          onRetry={() => void d.career.refetch()}
          isLoading={d.career.isLoading}
          readinessScore={d.readinessScore}
          readinessLevelLabel={
            d.readinessLevel
              ? d.readinessLevelLabel[d.readinessLevel] || d.readinessLevel
              : "No evidence yet"
          }
          progressLabel={d.progressLabel}
          progressUnavailableNote={d.progressUnavailableNote}
          interviewsTaken={d.interviewsTaken}
          assessmentsLoading={d.assessments.isLoading}
          assessmentsError={d.assessments.isError}
          interviewsThisWeek={d.interviewsThisWeek}
          avgScore={d.avgScore}
          targetRole={d.targetRole}
          readinessSummary={d.readinessSummary}
        />
        <CareerAnalysis
          strengthItems={d.strengthItems}
          improveItems={d.improveItems}
          readinessSummary={d.readinessSummary}
          recommendedTopics={d.dash?.recommended_topics ?? []}
          chartPoints={d.chartPoints}
          assessmentsLoading={d.assessments.isLoading}
          roadmapSteps={d.roadmapSteps}
          reviewBusy={a.reviewBusy}
          onStartStep={(step) =>
            a.startRecommended.mutate({
              subject: step.subject,
              track_type: step.track_type || "topic",
            })
          }
        />
        <CareerNextSteps
          career={d.career.data}
          focusTrackId={d.focusTrackId}
          reviewBusy={a.reviewBusy}
          reviewNextAction={d.review?.next_action}
          primaryNext={d.primaryNext}
          onNextAction={a.handleNextAction}
          onDefend={() =>
            openStartTrack(
              d.trackList.find((t) => t.id === d.focusTrackId),
              false,
              true,
            )
          }
          onPracticeWeak={() =>
            openStartTrack(
              d.trackList.find((t) => t.id === d.focusTrackId),
              true,
              false,
            )
          }
        />
      </section>
    </>
  );
}
