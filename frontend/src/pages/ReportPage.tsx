import { useState, type ReactNode } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ApiError, api, type Report } from "../lib/api";
import { AI_REVIEWED_NOT_EXECUTED } from "../features/coding-workspace";
import {
  deriveReportViewState,
  nextReportPollInterval,
} from "../lib/feedbackStatus";
import Badge from "../components/ui/Badge";
import { HabitsPanel } from "../features/answer-patterns/HabitsPanel";
import { GuidedSummaryPanel } from "../features/guided-summary";
import DiagnosticSection from "../components/DiagnosticSection";
import StartInterviewModal from "../components/StartInterviewModal";
import { COVERAGE_TONE, LEVEL_TONE } from "../lib/status";

function StatusShell({
  state,
  title,
  detail,
  tone,
  children,
}: {
  state: string;
  title: string;
  detail: string;
  tone: "neutral" | "progress" | "danger";
  children?: ReactNode;
}) {
  const toneClass =
    tone === "danger"
      ? "border-rose-200 bg-rose-50/60"
      : tone === "progress"
        ? "border-line bg-surface"
        : "border-stone-200 bg-surface";

  return (
    <div
      className={`mx-auto max-w-lg rounded-lg border border-line bg-surface p-8 text-center ${toneClass}`}
      data-testid="report-status"
      data-state={state}
    >
      {tone === "progress" && (
        <div
          className="mx-auto mb-4 h-1.5 w-24 overflow-hidden rounded-full bg-accent-soft"
          aria-hidden
        >
          <div className="h-full w-1/2 animate-pulse rounded-full bg-accent" />
        </div>
      )}
      <p className="text-base font-semibold text-stone-900">{title}</p>
      <p className="mt-2 text-sm leading-relaxed text-stone-600">{detail}</p>
      {children}
    </div>
  );
}

export default function ReportPage() {
  const { trackId, sessionId } = useParams();
  const [pollsSoFar, setPollsSoFar] = useState(0);
  const [practiceOpen, setPracticeOpen] = useState(false);

  const report = useQuery({
    queryKey: ["report", sessionId],
    queryFn: async () => {
      try {
        return await api<Report>(`/sessions/${sessionId}/report`);
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) {
          setPollsSoFar((n) => n + 1);
        }
        throw err;
      }
    },
    refetchInterval: (q) => {
      const err = q.state.error;
      const status = err instanceof ApiError ? err.status : undefined;
      return nextReportPollInterval({
        hasData: !!q.state.data,
        errorStatus: status,
        pollsSoFar,
      });
    },
    retry: false,
  });

  const errorStatus =
    report.error instanceof ApiError ? report.error.status : undefined;
  const view = deriveReportViewState({
    hasData: !!report.data,
    isLoading: report.isLoading,
    isFetching: report.isFetching,
    errorStatus,
    pollsSoFar,
  });

  if (view === "loading" || view === "pending" || view === "generating") {
    const title =
      view === "generating"
        ? "Generating feedback…"
        : view === "pending"
          ? "Feedback pending"
          : "Loading report…";
    const detail =
      view === "generating"
        ? "Your interview is complete. We are building the evidence-based report now."
        : view === "pending"
          ? "Your interview is complete. Feedback has not been generated yet."
          : "Checking whether your report is ready…";
    return (
      <StatusShell state={view} title={title} detail={detail} tone="progress">
        <Link
          to={`/tracks/${trackId}`}
          className="mt-5 inline-block text-sm font-medium text-accent-fg hover:underline"
        >
          ← Back to track
        </Link>
      </StatusShell>
    );
  }

  if (view === "failed") {
    const message =
      report.error instanceof Error
        ? report.error.message
        : "Feedback generation failed or timed out.";
    return (
      <StatusShell
        state="failed"
        title="Feedback generation failed"
        detail={message}
        tone="danger"
      >
        <div className="mt-5 flex flex-wrap items-center justify-center gap-3">
          <button
            type="button"
            onClick={() => {
              setPollsSoFar(0);
              report.refetch();
            }}
            className="palette-fixed rounded-md bg-rose-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-rose-800"
          >
            Retry
          </button>
          <Link
            to={`/tracks/${trackId}`}
            className="text-sm font-medium text-accent-fg hover:underline"
          >
            ← Back to track
          </Link>
        </div>
      </StatusShell>
    );
  }

  const data = report.data!;
  const c = data.content;
  const maxTurns = data.max_turns ?? 15;
  const attempted =
    data.questions_attempted ?? c.question_assessments?.length ?? 0;
  const score = data.overall_score;
  const level = data.performance_level ?? "Not assessed";

  return (
    <div className="space-y-5" data-testid="report-status" data-state="ready">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-ink-soft">
            Feedback ready
          </p>
          <h1 className="text-xl font-semibold tracking-tight">Feedback report</h1>
          {c.persona_name && (
            <p className="mt-1 text-sm text-ink-soft" data-testid="persona-header">
              Interviewed by {c.persona_name}
            </p>
          )}
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/profile"
            className="rounded-md border border-line bg-surface px-3 py-2 text-sm font-semibold text-ink hover:bg-page"
          >
            Profile dashboard
          </Link>
          <Link
            to={`/tracks/${trackId}`}
            className="rounded-md border border-stone-200 bg-surface px-3 py-2 text-sm font-medium text-stone-700 hover:bg-stone-50"
          >
            ← Back to track
          </Link>
        </div>
      </div>

      {data.status === "needs_key" && (
        <p
          role="status"
          data-testid="report-needs-key"
          className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800"
        >
          This report only reflects your saved answer evaluations because no AI model is
          configured for your account.{" "}
          <Link
            to="/profile#ai-providers"
            data-testid="report-add-key"
            className="font-semibold underline"
          >
            Add a key in Profile
          </Link>{" "}
          and the full report is generated automatically.
        </p>
      )}
      {data.status === "pending" && (
        <p
          role="status"
          data-testid="report-pending"
          className="rounded-lg border border-line bg-surface px-4 py-3 text-sm text-ink-soft"
        >
          Your full report is being generated now. Reload in a moment.
        </p>
      )}

      {sessionId && <GuidedSummaryPanel sessionId={sessionId} />}
      <HabitsPanel habits={data.habits} />

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-lg border border-line bg-surface p-4 text-center shadow-card sm:col-span-2 lg:col-span-1">
          <p className="text-[11px] font-medium uppercase tracking-wide text-ink-soft">
            Overall score
          </p>
          <p className="mt-1 text-5xl font-semibold tabular-nums leading-none tracking-tight text-ink">
            {score != null ? `${score}%` : "—"}
          </p>
        </div>
        <div className="rounded-lg border border-stone-200 bg-surface p-4 text-center">
          <p className="text-[11px] font-medium uppercase tracking-wide text-stone-500">
            Questions answered
          </p>
          <p className="mt-1 text-2xl font-semibold tabular-nums text-stone-900">
            {attempted}
            <span className="text-sm font-medium text-stone-400">
              {c.length_policy_version === "v1" ? ` up to ${maxTurns}` : `/${maxTurns}`}
            </span>
          </p>
        </div>
        <div className="rounded-lg border border-stone-200 bg-surface p-4 text-center">
          <p className="text-[11px] font-medium uppercase tracking-wide text-stone-500">
            Performance level
          </p>
          <p className="mt-1 text-lg font-semibold text-stone-900">{level}</p>
        </div>
        <div className="rounded-lg border border-stone-200 bg-surface p-4 text-center">
          <p className="text-[11px] font-medium uppercase tracking-wide text-stone-500">
            Coverage
          </p>
          <p className="mt-1 text-lg font-semibold text-stone-900">
            {c.coverage_status}
          </p>
        </div>
      </div>

      <section className="rounded-lg border border-stone-200 bg-surface p-5">
        <h2 className="text-sm font-semibold text-stone-600">AI assessment summary</h2>
        <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">
          <Badge tone={COVERAGE_TONE[c.coverage_status.toLowerCase()] ?? "neutral"}>
            {c.coverage_status}
          </Badge>
          <span className="text-stone-400">{c.session_mode} interview</span>
          {c.persona_name && (
            <span className="text-stone-500" data-testid="persona-interviewed-by">
              Interviewed by {c.persona_name}
            </span>
          )}
          {c.practice_label && (
            <span
              className="rounded-md bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-900"
              data-testid="practice-label"
            >
              {c.practice_label}
            </span>
          )}
          {(c.coding_review_note ||
            c.question_assessments.some((q) => q.executed === false)) && (
            <span
              className="rounded-md bg-stone-100 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-stone-700"
              data-testid="ai-reviewed-badge"
            >
              {c.coding_review_note || AI_REVIEWED_NOT_EXECUTED}
            </span>
          )}
        </div>
        <p className="mt-3 text-sm leading-relaxed text-stone-800">
          {c.summary_overview}
        </p>
      </section>

      <section>
        <h2 className="mb-2 text-sm font-semibold text-stone-600">
          Topic-wise competencies
        </h2>
        <div className="grid gap-3 sm:grid-cols-2">
          {c.competency_assessments.map((comp) => (
            <div
              key={comp.competency_name}
              className="rounded-lg border border-stone-200 bg-surface p-4"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-medium text-stone-900">
                  {comp.competency_name}
                </span>
                {comp.level ? (
                  <Badge tone={LEVEL_TONE[comp.level] ?? "neutral"} className="shrink-0">
                    {comp.level}
                  </Badge>
                ) : (
                  <span className="shrink-0 rounded-md bg-stone-100 px-2 py-0.5 text-[11px] text-stone-500">
                    {comp.assessment_status.toLowerCase().replaceAll("_", " ")}
                  </span>
                )}
              </div>
              {comp.observation && (
                <p className="mt-2 text-xs leading-relaxed text-stone-500">
                  {comp.observation}
                </p>
              )}
            </div>
          ))}
        </div>
      </section>

      {!!c.diagnostics?.independent_retests?.length && (
        <section className="rounded-lg border border-line bg-surface p-4">
          <h2 className="font-semibold text-ink">Independent retests</h2>
          <p className="text-sm text-ink-soft">You answered different questions well without help across sessions.</p>
          <ul className="mt-2 list-inside list-disc text-sm">
            {c.diagnostics.independent_retests.map((concept) => <li key={concept}>{concept}</li>)}
          </ul>
        </section>
      )}
      <DiagnosticSection
        diagnostics={c.diagnostics}
        onPracticeWeak={() => setPracticeOpen(true)}
      />
      <div
        className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-line bg-surface p-4"
        data-testid="report-career-next"
      >
        <div className="min-w-0">
          <p className="text-sm font-semibold text-ink">What to do next</p>
          <p className="mt-1 text-xs text-ink-soft">
            Practice weak areas from this report, or open career readiness for your roadmap.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setPracticeOpen(true)}
            className="rounded-md bg-accent px-3 py-2 text-xs font-semibold text-white hover:bg-accent-strong"
          >
            Practice weak areas
          </button>
          <Link
            to="/readiness"
            className="rounded-md border border-line bg-page px-3 py-2 text-xs font-semibold text-ink hover:bg-surface"
          >
            Career readiness
          </Link>
        </div>
      </div>
      <StartInterviewModal
        track={
          practiceOpen && trackId
            ? { id: trackId, subject: "Practice weak areas" }
            : null
        }
        onClose={() => setPracticeOpen(false)}
        initialFocusWeak
      />

      <div className="grid gap-4 md:grid-cols-2">
        <section className="rounded-lg border border-stone-200 bg-surface p-5">
          <h2 className="text-sm font-semibold text-stone-600">
            Technical strengths
          </h2>
          <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-stone-800">
            {c.strengths.length === 0 && (
              <li className="list-none pl-0 text-stone-400">None recorded</li>
            )}
            {c.strengths.map((s) => (
              <li key={s}>{s}</li>
            ))}
          </ul>
        </section>
        <section className="rounded-lg border border-stone-200 bg-surface p-5">
          <h2 className="text-sm font-semibold text-stone-600">
            Areas for improvement
          </h2>
          <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-stone-800">
            {c.improvement_areas.length === 0 && (
              <li className="list-none pl-0 text-stone-400">None recorded</li>
            )}
            {c.improvement_areas.map((s) => (
              <li key={s}>{s}</li>
            ))}
          </ul>
        </section>
      </div>

      <section className="rounded-lg border border-line bg-accent-soft p-5">
        <h2 className="text-sm font-semibold text-ink">
          Personalized improvement plan
        </h2>
        <ol className="mt-2 list-decimal space-y-1.5 pl-5 text-sm text-accent-ink">
          {c.recommendations.map((s) => (
            <li key={s}>{s}</li>
          ))}
        </ol>
      </section>

      <section className="rounded-lg border border-stone-200 bg-surface p-5">
        <h2 className="text-sm font-semibold text-stone-600">
          Question-by-question evidence
        </h2>
        <p className="mt-1 text-xs text-stone-500">
          Scores reflect independently assessed answers. Coached and ungraded
          responses remain available for review.
        </p>
        <div className="mt-3 space-y-3">
          {c.question_assessments.map((qa) => (
            <details
              key={qa.turn_index}
              className="min-w-0 rounded-md border border-line bg-page p-4 [overflow-wrap:anywhere] open:bg-surface open:shadow-sm"
              data-testid={`report-qa-${qa.turn_index}`}
            >
              <summary className="cursor-pointer text-sm text-stone-800">
                {qa.assisted && <Badge tone="info" className="mr-2">Coached</Badge>}
                {qa.assessed === false ? (
                  <Badge className="mr-2">Ungraded</Badge>
                ) : !qa.assisted && (
                  <Badge tone={COVERAGE_TONE[qa.coverage] ?? "neutral"} className="mr-2">
                    {qa.coverage}
                    {(qa.coverage_pct ?? qa.score) != null
                      ? ` · ${qa.coverage_pct ?? qa.score}%`
                      : ""}
                  </Badge>
                )}
                {(qa.executed === false || qa.review_label) && (
                  <span className="mr-2 rounded-md bg-stone-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-stone-700">
                    {qa.review_label || AI_REVIEWED_NOT_EXECUTED}
                  </span>
                )}
                <span className="font-semibold">Q{qa.turn_index}</span>
                {qa.question ? (
                  <span className="text-stone-600"> — {qa.question}</span>
                ) : (
                  <span className="text-stone-600"> — {qa.observation}</span>
                )}
              </summary>

              <div className="mt-3 space-y-3 text-sm">
                {qa.question && (
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-stone-500">
                      Question
                    </p>
                    <p className="mt-1 whitespace-pre-wrap text-stone-800">
                      {qa.question}
                    </p>
                  </div>
                )}
                {qa.scenario && (
                  <p className="whitespace-pre-wrap rounded-md bg-amber-50 px-3 py-2 text-amber-950">
                    {qa.scenario}
                  </p>
                )}
                {qa.expected_value != null && (
                  <p data-testid="numeric-expected">
                    Expected: {qa.expected_value}
                    {qa.unit ? ` ${qa.unit}` : ""}
                  </p>
                )}
                {qa.code_snippet && (
                  <pre className="palette-fixed overflow-x-auto rounded-md bg-stone-900 p-3 font-mono text-xs text-stone-100">
                    {qa.code_snippet}
                  </pre>
                )}
                {qa.chosen_option && (
                  <p className="text-stone-800" data-testid="mcq-chosen">
                    Chosen: {qa.chosen_option}
                    {qa.correct_option ? ` · Correct: ${qa.correct_option}` : ""}
                  </p>
                )}
                {qa.evidence_excerpt && (
                  <figure className="border-l-2 border-accent-fg pl-3">
                    <figcaption className="text-xs font-semibold text-ink-soft">
                      Evidence from your answer
                    </figcaption>
                    <blockquote className="mt-1 whitespace-pre-wrap text-ink">
                      “{qa.evidence_excerpt}”
                    </blockquote>
                    {qa.answer && (
                      <a
                        href={`#answer-${qa.turn_index}`}
                        className="mt-1 inline-block text-xs font-semibold text-accent-fg underline underline-offset-2"
                      >
                        Read the full answer
                      </a>
                    )}
                  </figure>
                )}
                {qa.answer && (
                  <div id={`answer-${qa.turn_index}`} tabIndex={-1} className="scroll-mt-24">
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-accent-ink">
                      Your answer
                    </p>
                    <p className="mt-1 whitespace-pre-wrap rounded-md bg-accent-soft px-3 py-2 text-accent-ink">
                      {qa.answer}
                    </p>
                  </div>
                )}
                {(qa.strengths?.length ?? 0) > 0 && (
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-emerald-700">
                      Strengths
                    </p>
                    <ul className="mt-1 list-disc space-y-1 pl-5 text-stone-800">
                      {qa.strengths!.map((s) => (
                        <li key={s}>{s}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {(qa.gaps?.length ?? 0) > 0 && (
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-amber-700">
                      Mistakes / missing concepts
                    </p>
                    <ul className="mt-1 list-disc space-y-1 pl-5 text-stone-800">
                      {qa.gaps!.map((g) => (
                        <li key={g}>{g}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {qa.expected_answer_explanation?.trim() && (
                  <div className="rounded-md bg-accent-soft/80 px-3 py-2.5">
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-accent-ink">
                      Expected answer / explanation
                    </p>
                    <p className="mt-1 whitespace-pre-wrap text-accent-ink">
                      {qa.expected_answer_explanation}
                    </p>
                  </div>
                )}
                {(qa.time_complexity?.trim() || qa.space_complexity?.trim()) && (
                  <div className="flex flex-wrap gap-2 text-xs">
                    {qa.time_complexity?.trim() && (
                      <span className="rounded-lg border border-stone-200 bg-stone-50 px-2.5 py-1 font-medium text-stone-700">
                        Time: {qa.time_complexity}
                      </span>
                    )}
                    {qa.space_complexity?.trim() && (
                      <span className="rounded-lg border border-stone-200 bg-stone-50 px-2.5 py-1 font-medium text-stone-700">
                        Space: {qa.space_complexity}
                      </span>
                    )}
                  </div>
                )}
                {qa.corrected_code?.trim() && (
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-stone-600">
                      Corrected code
                    </p>
                    <pre className="palette-fixed mt-1 max-h-56 overflow-auto rounded-md border border-line bg-stone-950 px-3 py-3 font-mono text-xs leading-relaxed whitespace-pre-wrap text-stone-200">
                      {qa.corrected_code}
                    </pre>
                  </div>
                )}
              </div>
            </details>
          ))}
        </div>
      </section>

      {c.unassessed_topics.length > 0 && (
        <p className="text-xs text-stone-400">
          Not assessed in this session ·{" "}
          {c.unassessed_topics.join(", ")}
        </p>
      )}
    </div>
  );
}
