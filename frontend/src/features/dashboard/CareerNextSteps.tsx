import { Link } from "react-router-dom";
import CompetencyOverview from "../../components/CompetencyOverview";
import ProjectPrepPanel from "../../components/ProjectPrepPanel";
import type { CareerIntelligence, NextAction } from "../../lib/api";

type PrimaryNext = {
  title: string;
  reason?: string;
  action_label?: string;
  href?: string | null;
  kind?: NextAction["kind"];
};

interface Props {
  career: CareerIntelligence | undefined;
  focusTrackId: string | undefined;
  reviewBusy: boolean;
  reviewNextAction: NextAction | null | undefined;
  primaryNext: PrimaryNext | null;
  onNextAction: (action: NextAction) => void;
  onDefend: () => void;
  onPracticeWeak: () => void;
  showCompetency?: boolean;
}

export default function CareerNextSteps({
  career,
  focusTrackId,
  reviewBusy,
  reviewNextAction,
  primaryNext,
  onNextAction,
  onDefend,
  onPracticeWeak,
  showCompetency = true,
}: Props) {
  return (
    <>
      {showCompetency && career && <CompetencyOverview data={career} compact />}

      <div className="grid gap-4 lg:grid-cols-2">
        <ProjectPrepPanel
          data={career?.project_intelligence}
          defense={career?.project_defense}
          canDefend={Boolean(focusTrackId)}
          onDefend={onDefend}
        />

        <article className="rounded-lg border border-line bg-surface p-5 shadow-card">
          <h3 className="text-sm font-semibold text-ink">Continuous preparation</h3>
          <p className="mt-1 text-xs text-ink-soft">
            Interview → Assessment → Evidence → Career Intelligence → Practice → Reassessment
          </p>
          {primaryNext ? (
            <div
              className="mt-4 rounded-xl border border-accent/20 bg-accent-soft/50 p-4"
              data-testid="career-preparation-loop"
            >
              <p className="text-[11px] font-semibold uppercase tracking-wide text-accent-ink">
                Next useful action
              </p>
              <p className="mt-1 text-sm font-semibold text-ink">{primaryNext.title}</p>
              {primaryNext.reason && (
                <p className="mt-1 text-xs text-ink-soft">{primaryNext.reason}</p>
              )}
              <div className="mt-3 flex flex-wrap gap-2" data-testid="career-next-actions">
                {reviewNextAction ? (
                  <button
                    type="button"
                    disabled={reviewBusy}
                    onClick={() => onNextAction(reviewNextAction)}
                    className="rounded-xl bg-accent px-3 py-2 text-xs font-semibold text-white hover:bg-accent-strong disabled:opacity-50"
                  >
                    {primaryNext.action_label || "Continue"}
                  </button>
                ) : primaryNext.href ? (
                  <Link
                    to={primaryNext.href}
                    className="rounded-xl bg-accent px-3 py-2 text-xs font-semibold text-white hover:bg-accent-strong"
                  >
                    {primaryNext.action_label || "Continue"}
                  </Link>
                ) : null}
                <button
                  type="button"
                  data-testid="practice-weak-areas"
                  disabled={!focusTrackId}
                  onClick={onPracticeWeak}
                  className="rounded-xl border border-line bg-page px-3 py-2 text-xs font-semibold text-ink hover:bg-surface disabled:opacity-50"
                >
                  Practice weak areas
                </button>
                <Link
                  to="/readiness"
                  className="rounded-xl border border-line bg-page px-3 py-2 text-xs font-semibold text-ink hover:bg-surface"
                >
                  Open Career Readiness
                </Link>
              </div>
            </div>
          ) : (
            <p className="mt-4 text-sm text-ink-faint">
              Complete an interview to unlock your next preparation action.
            </p>
          )}
          {career?.disclaimer && (
            <p className="mt-3 text-[11px] text-ink-faint">{career.disclaimer}</p>
          )}
        </article>
      </div>
    </>
  );
}
