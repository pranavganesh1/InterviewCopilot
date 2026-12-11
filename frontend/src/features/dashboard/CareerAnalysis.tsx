import { Link } from "react-router-dom";
import DashboardProgressChart from "../../components/DashboardProgressChart";

export type DashboardRoadmapStep = {
  id: string;
  title: string;
  why: string;
  practise: string;
  track_type: string;
  subject: string;
  action_label: string;
  priority?: string;
  completion?: string;
  evidence?: string;
};

export type ChartPoint = { label: string; overall: number | null; technical: number | null };

function briefCopy(text: string) {
  if (/interview|feedback|weakness|report/i.test(text)) {
    return "Recommended from interview feedback.";
  }
  return text.length > 90 ? `${text.slice(0, 87)}…` : text;
}

interface Props {
  strengthItems: string[];
  improveItems: string[];
  readinessSummary: string | undefined;
  recommendedTopics: string[];
  chartPoints: ChartPoint[];
  assessmentsLoading: boolean;
  roadmapSteps: DashboardRoadmapStep[];
  reviewBusy: boolean;
  showChart?: boolean;
  showStrengths?: boolean;
  onStartStep: (step: DashboardRoadmapStep) => void;
}

export default function CareerAnalysis({
  strengthItems,
  improveItems,
  readinessSummary,
  recommendedTopics,
  chartPoints,
  assessmentsLoading,
  roadmapSteps,
  reviewBusy,
  showChart = true,
  showStrengths = true,
  onStartStep,
}: Props) {
  return (
    <div className={`grid gap-4 ${showChart && showStrengths ? "xl:grid-cols-3" : ""}`}>
      {showStrengths && (
      <article className="rounded-lg border border-line bg-surface p-5 shadow-card xl:col-span-1">
        <h3 className="text-sm font-semibold text-ink">Strength &amp; Weakness Analysis</h3>
        <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-1">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
              Your Strengths
            </p>
            {strengthItems.length === 0 ? (
              <p className="mt-2 text-sm text-ink-faint">No strengths with enough evidence yet.</p>
            ) : (
              <ul className="mt-2 space-y-2">
                {strengthItems.map((item) => (
                  <li key={item} className="flex items-start gap-2 text-sm text-ink">
                    <span className="mt-0.5 text-emerald-600" aria-hidden="true">✓</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-rose-700">
              Areas to Improve
            </p>
            {improveItems.length === 0 ? (
              <p className="mt-2 text-sm text-ink-faint">No demonstrated gaps yet.</p>
            ) : (
              <ul className="mt-2 space-y-2">
                {improveItems.map((item) => (
                  <li key={item} className="flex items-start gap-2 text-sm text-ink">
                    <span className="mt-0.5 text-orange-500" aria-hidden="true">!</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
        {(readinessSummary || recommendedTopics.length) && (
          <div className="mt-4 rounded-xl bg-accent-soft/60 p-3">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-accent-ink">
              Key Insight
            </p>
            <p className="mt-1 text-sm text-ink">
              {readinessSummary ||
                `Recommended focus: ${recommendedTopics.slice(0, 3).join(", ")}`}
            </p>
          </div>
        )}
      </article>
      )}

      {showChart && (
      <article className="rounded-lg border border-line bg-surface p-5 shadow-card">
        <div className="flex items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-ink">Progress Overview</h3>
          <span className="text-[11px] text-ink-faint">Last {Math.max(chartPoints.length, 1)} interviews</span>
        </div>
        <div className="mt-3">
          <DashboardProgressChart
            points={chartPoints}
            emptyMessage={
              assessmentsLoading
                ? "Loading progress…"
                : "Complete interviews to see progress."
            }
          />
        </div>
      </article>
      )}

      <article className="rounded-lg border border-line bg-surface p-5 shadow-card">
        <h3 className="text-sm font-semibold text-ink">Preparation Roadmap</h3>
        {roadmapSteps.length === 0 ? (
          <p className="mt-3 text-sm text-ink-faint">
            Finish onboarding or interviews to unlock a roadmap.
          </p>
        ) : (
          <ol className="mt-3 space-y-3" data-testid="dashboard-roadmap">
            {roadmapSteps.map((step, index) => {
              const priority = step.priority || (index === 0 ? "high" : "medium");
              const completion = step.completion ?? null;
              const evidence = step.evidence || step.practise;
              return (
                <li key={step.id} className="flex gap-3">
                  <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-accent-soft text-xs font-bold text-accent-ink">
                    {index + 1}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="text-sm font-semibold text-ink">
                      {String(step.title || "Step").replace(/^revisit:\s*/i, "")}
                    </p>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                          /high/i.test(priority)
                            ? "bg-rose-50 text-rose-700"
                            : "bg-amber-50 text-amber-800"
                        }`}
                      >
                        {/high/i.test(priority) ? "High Priority" : "Medium"}
                      </span>
                      {completion && (
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                            completion === "completed"
                              ? "bg-emerald-50 text-emerald-800"
                              : completion === "in_progress"
                                ? "bg-sky-50 text-sky-800"
                                : "bg-stone-100 text-stone-600"
                          }`}
                        >
                          {completion === "completed"
                            ? "Completed"
                            : completion === "in_progress"
                              ? "In progress"
                              : "Not started"}
                        </span>
                      )}
                    </div>
                    {step.why && (
                      <p className="mt-0.5 text-xs text-ink-soft">{briefCopy(step.why)}</p>
                    )}
                    {evidence && (
                      <details className="mt-1">
                        <summary className="cursor-pointer text-[11px] font-medium text-ink-faint">
                          Evidence
                        </summary>
                        <p className="mt-1 text-[11px] text-ink-faint">{evidence}</p>
                      </details>
                    )}
                    {step.subject && completion !== "completed" && (
                      <button
                        type="button"
                        disabled={reviewBusy}
                        onClick={() => onStartStep(step)}
                        className="mt-1.5 text-xs font-semibold text-accent-ink hover:underline disabled:opacity-50"
                      >
                        {step.action_label || "Start"}
                      </button>
                    )}
                  </div>
                </li>
              );
            })}
          </ol>
        )}
        <Link
          to="/readiness"
          className="mt-4 inline-flex text-xs font-semibold text-accent-ink hover:underline"
        >
          View Full Roadmap →
        </Link>
      </article>
    </div>
  );
}
