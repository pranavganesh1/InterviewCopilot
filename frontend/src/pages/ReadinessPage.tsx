import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  ApiError,
  api,
  type CareerAssessment,
  type CareerIntelligence,
  type Competency,
  type ReadinessClaim,
  type ReadinessResult,
  type Track,
} from "../lib/api";
import ReadinessDashboard from "../components/ReadinessDashboard";
import StartInterviewModal from "../components/StartInterviewModal";

function legacyCompetency(name: string, state: string, reason: string): Competency {
  return {
    domain: "technical",
    name,
    state,
    required: false,
    strength: null,
    confidence: null,
    reason,
    next: "",
    criteria: null,
    evidence: [],
  };
}

function assessmentView(career: CareerIntelligence): CareerAssessment {
  if (career.assessment) return career.assessment;
  const gaps = career.knowledge_gaps;
  const competencies = [
    ...(career.strengths ?? []).map((row) =>
      legacyCompetency(row.concept, "Demonstrated strength", row.evidence_label || row.last_coverage || "Interview evidence"),
    ),
    ...(career.developing ?? []).map((row) =>
      legacyCompetency(row.concept, "Developing", row.evidence_label || row.last_coverage || "Partially demonstrated"),
    ),
    ...(career.improvement_areas ?? []).map((row) =>
      legacyCompetency(row.concept, "Needs improvement", row.evidence_label || row.last_coverage || "Interview evidence"),
    ),
    ...(gaps?.insufficient_evidence ?? []).map((row) =>
      legacyCompetency(row.concept || "Skill", "Insufficient evidence", "Insufficient evidence"),
    ),
    ...(gaps?.not_assessed?.length ? gaps.not_assessed : career.not_yet_assessed ?? []).map((name) =>
      legacyCompetency(name, "Not assessed", "Not assessed."),
    ),
  ];
  const counts = {
    "Demonstrated strength": competencies.filter((item) => item.state === "Demonstrated strength").length,
    Developing: competencies.filter((item) => item.state === "Developing").length,
    "Needs improvement": competencies.filter((item) => item.state === "Needs improvement").length,
    "Insufficient evidence": competencies.filter((item) => item.state === "Insufficient evidence").length,
    "Not assessed": competencies.filter((item) => item.state === "Not assessed").length,
  };
  return {
    role: career.career_readiness?.target_role || "",
    requirements: [],
    coverage: null,
    covered: 0,
    counts,
    competencies,
    actions: (career.roadmap ?? []).map((step) => ({
      name: step.topic || "Preparation",
      domain: "technical" as const,
      reason: step.reason || "",
      step: step.activity || "",
      objective: step.topic,
    })),
    history: [],
  };
}

const STATUS_LABEL: Record<ReadinessClaim["status"], string> = {
  clear: "Clear",
  add_detail: "Add detail",
  be_ready: "Be ready to explain",
};

const STATUS_CLASS: Record<ReadinessClaim["status"], string> = {
  clear: "bg-emerald-50 text-emerald-800 ring-emerald-200",
  add_detail: "bg-[#FEF9C3] text-stone-900 ring-[#FACC15]",
  be_ready: "bg-[#FEF9C3] text-stone-900 ring-[#FACC15]",
};

function ClaimRow({ claim }: { claim: ReadinessClaim }) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState(false);
  const copyTimerRef = useRef<number | null>(null);
  const expandable = claim.status !== "clear";

  useEffect(() => {
    return () => {
      if (copyTimerRef.current !== null) {
        window.clearTimeout(copyTimerRef.current);
      }
    };
  }, []);

  async function copyPhrasing() {
    if (!claim.stronger_phrasing) return;
    if (copyTimerRef.current !== null) {
      window.clearTimeout(copyTimerRef.current);
      copyTimerRef.current = null;
    }
    try {
      await navigator.clipboard.writeText(claim.stronger_phrasing);
      setCopyError(false);
      setCopied(true);
    } catch {
      setCopied(false);
      setCopyError(true);
    }
    copyTimerRef.current = window.setTimeout(() => {
      copyTimerRef.current = null;
      setCopied(false);
      setCopyError(false);
    }, 1500);
  }

  return (
    <div className="rounded-xl border border-stone-200 bg-white p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <p className="min-w-0 flex-1 text-sm font-medium text-ink">{claim.claim}</p>
        <span
          className={`shrink-0 rounded-full px-2 py-0.5 text-sm font-semibold ring-1 ${STATUS_CLASS[claim.status]}`}
        >
          {STATUS_LABEL[claim.status]}
        </span>
      </div>
      <blockquote className="mt-2 border-l-2 border-accent/40 pl-3 text-xs italic text-ink-soft">
        “{claim.excerpt}”
      </blockquote>
      {claim.status_reason && (
        <p className="mt-2 text-xs text-ink-soft">{claim.status_reason}</p>
      )}
      {expandable && (
        <div className="mt-3">
          <button
            type="button"
            aria-expanded={open}
            onClick={() => setOpen((v) => !v)}
            className="text-xs font-semibold text-accent-ink underline-offset-2 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
          >
            {open ? "Hide preparation tips" : "Questions you may face"}
          </button>
          {open && (
            <div className="mt-2 space-y-3 rounded-xl bg-[#FEF9C3]/40 p-3 motion-safe:transition-opacity">
              <div>
                <h4 className="text-sm font-semibold uppercase tracking-wide text-ink-soft">
                  Questions you may face
                </h4>
                <ul className="mt-1 list-disc space-y-1 pl-4 text-sm text-ink">
                  {claim.questions.map((q) => (
                    <li key={q}>{q}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h4 className="text-sm font-semibold uppercase tracking-wide text-ink-soft">
                  How to strengthen
                </h4>
                <ul className="mt-1 list-disc space-y-1 pl-4 text-sm text-ink">
                  {claim.tips.map((tip) => (
                    <li key={tip}>{tip}</li>
                  ))}
                </ul>
              </div>
              {claim.stronger_phrasing && (
                <div className="flex flex-wrap items-start justify-between gap-2 rounded-md border border-line bg-surface p-2.5">
                  <p className="min-w-0 flex-1 text-sm text-ink">
                    <span className="font-semibold">Stronger phrasing (if accurate): </span>
                    {claim.stronger_phrasing}
                  </p>
                  <button
                    type="button"
                    onClick={copyPhrasing}
                    className="shrink-0 rounded-md border border-line px-2 py-1 text-xs font-semibold text-ink hover:bg-page focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
                  >
                    {copied ? "Copied" : copyError ? "Copy failed" : "Copy"}
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function ReadinessPage() {
  const [practiceOpen, setPracticeOpen] = useState(false);
  const [defenseOpen, setDefenseOpen] = useState(false);
  const [defenseTrack, setDefenseTrack] = useState<Track | null>(null);
  const [expandedEdit, setExpandedEdit] = useState<string | null>(null);

  const readiness = useMutation({
    mutationFn: (refresh: boolean) =>
      api<ReadinessResult>("/vault/readiness", {
        method: "POST",
        body: JSON.stringify({ refresh }),
      }),
  });

  const tracks = useQuery({
    queryKey: ["tracks"],
    queryFn: () => api<Track[]>("/tracks"),
  });

  const career = useQuery({
    queryKey: ["career-intelligence"],
    queryFn: () => api<CareerIntelligence>("/me/career-intelligence"),
    retry: false,
  });

  const readinessStarted = useRef(false);
  useEffect(() => {
    // React StrictMode replays mount effects in development. This mutation is
    // an action with a per-user rate limit, so keep the mount trigger one-shot.
    if (readinessStarted.current) return;
    readinessStarted.current = true;
    readiness.mutate(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const root = document.documentElement;
    const previous = root.style.scrollPaddingTop;
    root.style.scrollPaddingTop = "5.5rem";
    return () => {
      root.style.scrollPaddingTop = previous;
    };
  }, []);

  const data = readiness.data;
  const practiceTrack = useMemo(() => {
    const list = tracks.data ?? [];
    const active = list.find(
      (t) => !t.archived && !t.recovery && (!t.brief_status || t.brief_status === "ready"),
    );
    return active ? { id: active.id, subject: active.subject } : null;
  }, [tracks.data]);

  const summary = data?.summary ?? { clear: 0, add_detail: 0, be_ready: 0 };
  const careerError =
    career.error instanceof ApiError
      ? career.error.message
      : career.error instanceof Error
        ? career.error.message
        : career.isError
          ? "Could not load career readiness."
          : null;

  return (
    <div className="w-full min-w-0 space-y-4 text-[15px] text-[#111827]" data-testid="readiness-page">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 items-start gap-3">
          <span className="grid h-11 w-11 shrink-0 place-items-center rounded-2xl bg-[#F0FDF4] text-[#166534]" aria-hidden="true">
            <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="1.8">
              <circle cx="12" cy="12" r="8" />
              <circle cx="12" cy="12" r="3" />
              <path d="M12 4v2M20 12h-2" strokeLinecap="round" />
            </svg>
          </span>
          <div className="min-w-0">
            <h1 className="text-2xl font-semibold tracking-tight sm:text-[28px]">Career Readiness</h1>
            <p className="mt-1 text-[15px] text-stone-600">
              Preparation for your target role from interview evidence.
            </p>
          </div>
        </div>
        <button
          type="button"
          disabled={readiness.isPending || career.isFetching}
          onClick={async () => {
            try {
              await readiness.mutateAsync(true);
            } catch {
              /* readiness.isError displays the mutation error banner. */
            }
            await career.refetch();
          }}
          className="inline-flex min-h-11 items-center rounded-xl border border-[#E5E7EB] bg-white px-4 py-2.5 text-sm font-semibold text-[#166534] transition hover:bg-[#F0FDF4] disabled:opacity-50"
        >
          Refresh
        </button>
      </div>

      {tracks.isError && <p role="alert">Couldn’t load tracks. <button className="underline" onClick={()=> void tracks.refetch()}>Reload tracks</button></p>}
      {career.isLoading && !career.data && (
        <div className="space-y-3" aria-busy="true" aria-label="Loading career readiness">
          <div className="h-24 animate-pulse rounded-2xl bg-stone-100 motion-reduce:animate-none" />
          <div className="h-32 animate-pulse rounded-2xl bg-stone-100 motion-reduce:animate-none" />
        </div>
      )}
      {careerError && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900" role="alert" data-testid="career-intelligence-error">
          <p className="font-semibold">
            {career.data
              ? "Couldn’t refresh career readiness — showing previous data"
              : "Couldn’t load career readiness"}
          </p>
          <p className="mt-1">{careerError}</p>
          <button type="button" className="mt-2 font-semibold underline-offset-2 hover:underline" onClick={() => void career.refetch()}>
            Retry
          </button>
        </div>
      )}
      {career.data && (
        <ReadinessDashboard
          data={assessmentView(career.data)}
          career={career.data}
          projects={career.data.project_intelligence}
          tracks={tracks.data ?? []}
          defend={setDefenseTrack}
          readiness={career.data.career_readiness}
          claimed={
            career.data.knowledge_gaps?.claimed_skills_without_interview ??
            career.data.knowledge_gaps?.unverified_claims ??
            []
          }
          onPracticeWeak={
            practiceTrack
              ? () => {
                  setDefenseOpen(false);
                  setPracticeOpen(true);
                }
              : undefined
          }
        />
      )}

      <section className="w-full min-w-0 rounded-2xl border border-[#E5E7EB] bg-white p-4 shadow-[0_8px_24px_rgba(17,24,39,0.04)] sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <h2 className="text-lg font-semibold text-[#111827]">Resume claim readiness</h2>
            <p className="mt-1 text-[15px] text-stone-600">
              Which resume claims interviewers often ask about, and how to explain them clearly.
            </p>
          </div>
          <p className="rounded-full bg-[#F0FDF4] px-3 py-1 text-sm text-[#166534]">
            Resume claims are not independently verified evidence.
          </p>
        </div>
      </section>

      <p
        className="rounded-xl border border-[#FACC15] bg-[#FEF9C3] px-3 py-2 text-sm text-[#111827]"
        data-testid="readiness-disclaimer"
      >
        {data?.disclaimer ||
          "Based only on what your resume says. We cannot verify claims. This helps you prepare."}
      </p>

      {readiness.isPending && !data && (
        <div className="space-y-3" aria-busy="true" aria-label="Loading readiness">
          <div className="h-16 animate-pulse rounded-2xl bg-stone-100 motion-reduce:animate-none" />
          <div className="h-28 animate-pulse rounded-2xl bg-stone-100 motion-reduce:animate-none" />
          <div className="h-28 animate-pulse rounded-2xl bg-stone-100 motion-reduce:animate-none" />
        </div>
      )}

      {readiness.isError && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900">
          <p>
            {readiness.error instanceof ApiError
              ? readiness.error.message
              : "Could not run the readiness check."}
          </p>
          <button
            type="button"
            className="mt-2 font-semibold underline-offset-2 hover:underline"
            onClick={() => readiness.mutate(false)}
          >
            Retry
          </button>
        </div>
      )}

      {data?.empty && (
        <div
          className="rounded-2xl border border-dashed border-[#E5E7EB] bg-white p-8 text-center"
          data-testid="readiness-empty"
        >
          <h2 className="text-base font-semibold text-[#111827]">No projects added yet</h2>
          <p className="mt-1 text-[15px] text-stone-600">{data.empty_hint}</p>
          <Link
            to="/onboarding"
            className="mt-4 inline-flex min-h-11 items-center rounded-xl bg-[#166534] px-4 py-2 text-sm font-semibold text-white hover:bg-[#14532d]"
          >
            Add projects in onboarding
          </Link>
        </div>
      )}

      {data && !data.empty && (
        <>
          <div
            className="grid grid-cols-3 gap-2 sm:gap-3"
            data-testid="readiness-summary"
          >
            {(
              [
                ["clear", "Clear", summary.clear],
                ["add_detail", "Add detail", summary.add_detail],
                ["be_ready", "Be ready", summary.be_ready],
              ] as const
            ).map(([key, label, count]) => (
              <div
                key={key}
                className="rounded-2xl border border-stone-200 bg-white p-3 text-center shadow-[0_6px_16px_rgba(17,17,17,0.04)]"
              >
                <p className="text-sm font-medium uppercase tracking-wide text-ink-soft">
                  {label}
                </p>
                <p className="mt-1 text-2xl font-semibold tabular-nums text-ink">{count}</p>
              </div>
            ))}
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={!practiceTrack || (data.claim_seeds?.length ?? 0) === 0}
              onClick={() => setPracticeOpen(true)}
              className="inline-flex min-h-11 items-center rounded-xl bg-[#166534] px-4 py-2 text-sm font-semibold text-white hover:bg-[#14532d] disabled:opacity-50"
            >
              Practice these claims
            </button>
            <button
              type="button"
              data-testid="defend-projects-cta"
              disabled={
                !practiceTrack ||
                !(data.items ?? []).some(
                  (item) => (item.category || "").toLowerCase() === "project",
                )
              }
              onClick={() => setDefenseOpen(true)}
              className="inline-flex min-h-11 items-center rounded-xl border border-stone-200 bg-white px-4 py-2 text-sm font-semibold text-ink hover:bg-green-50 disabled:opacity-50"
            >
              Defend my projects
            </button>
            <Link
              to="/onboarding"
              className="inline-flex min-h-11 items-center rounded-xl border border-stone-200 bg-white px-4 py-2 text-sm font-semibold text-ink hover:bg-green-50"
            >
              Edit profile
            </Link>
          </div>
          {!practiceTrack && !tracks.isLoading && !tracks.isError && (
            <p className="text-sm text-stone-600">
              Create a ready interview track on{" "}
              <Link to="/tracks" className="font-semibold text-[#166534] underline underline-offset-4">
                Tracks
              </Link>{" "}
              to practice claims or defend projects.
            </p>
          )}

          {(data.consistency_hints?.length ?? 0) > 0 && (
            <section className="rounded-2xl border border-[#FACC15] bg-[#FEF9C3]/60 p-4">
              <h2 className="text-sm font-semibold text-ink">Connections to prepare</h2>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-ink-soft">
                {data.consistency_hints.map((hint) => (
                  <li key={hint.message}>{hint.message}</li>
                ))}
              </ul>
            </section>
          )}

          <div className="space-y-4">
            {data.items.map((item) => (
              <section
                key={item.vault_item_id}
                className="rounded-2xl border border-stone-200 bg-white p-4 shadow-[0_6px_16px_rgba(17,17,17,0.04)]"
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold uppercase tracking-wide text-ink-soft">
                      {item.category}
                    </p>
                    <h2 className="text-base font-semibold text-ink" title={item.title}>
                      {item.title}
                    </h2>
                  </div>
                  <Link
                    to="/onboarding"
                    onClick={() => setExpandedEdit(item.vault_item_id)}
                    className="text-xs font-semibold text-accent-ink underline-offset-2 hover:underline"
                  >
                    Edit in vault
                  </Link>
                </div>
                <div className="mt-3 space-y-2">
                  {item.claims.length === 0 ? (
                    <p className="text-sm text-ink-faint">No probe-worthy claims spotted here.</p>
                  ) : (
                    item.claims.map((claim, index) => (
                      <ClaimRow key={`${item.vault_item_id}-${index}-${claim.excerpt}`} claim={claim} />
                    ))
                  )}
                </div>
                {expandedEdit === item.vault_item_id && (
                  <p className="sr-only">Opening vault editor for {item.title}</p>
                )}
              </section>
            ))}
          </div>
        </>
      )}

      <StartInterviewModal
        track={practiceOpen ? practiceTrack : null}
        onClose={() => setPracticeOpen(false)}
        initialUseResume
        claimSeeds={data?.claim_seeds ?? []}
      />
      <StartInterviewModal
        track={defenseTrack ? {id:defenseTrack.id, subject:defenseTrack.subject} : defenseOpen ? practiceTrack : null}
        onClose={() => { setDefenseOpen(false); setDefenseTrack(null); }}
        initialUseResume
        initialDefenseMode
        claimSeeds={data?.claim_seeds ?? []}
      />
    </div>
  );
}
