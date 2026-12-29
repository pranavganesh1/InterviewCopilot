import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import type { AssessmentSummary, CareerConceptEvidence, CareerIntelligence } from "../../lib/api";
import { useDashboard } from "./DashboardContext";
import InterviewHistory from "./InterviewHistory";
import { formatDate } from "./helpers";

type WindowSize = 5 | 10 | "all";
type CompetencyKey = "strengths" | "improve" | "developing" | "not_assessed" | "claims";

const PAGE = 5;

function coverageLabel(value?: string | null) {
  const text = (value || "").toLowerCase();
  if (text === "excellent") return "Strong";
  if (text === "good") return "Good";
  if (text === "partial") return "Partial";
  if (text === "none") return "Not shown";
  if (text === "complete") return "Complete";
  if (text === "minimal") return "Minimal";
  if (!text) return null;
  return text.replaceAll("_", " ");
}

function interviewCoverage(value: string) {
  return coverageLabel(value) || value || "—";
}

export default function ProgressWorkspace() {
  const { a, d } = useDashboard();
  const career = d.career.data;
  const rows = d.visibleAssessments;
  const [windowSize, setWindowSize] = useState<WindowSize>(5);
  const [chartTopic, setChartTopic] = useState("all");
  const [chartMode, setChartMode] = useState("all");
  const [category, setCategory] = useState<CompetencyKey | null>(null);
  const [focusAll, setFocusAll] = useState(false);
  const [evidence, setEvidence] = useState<CareerConceptEvidence | null>(null);
  const [query, setQuery] = useState("");
  const [tableTopic, setTableTopic] = useState("all");
  const [tableMode, setTableMode] = useState("all");
  const [page, setPage] = useState(0);

  const groups = useMemo(() => competencyGroups(career), [career]);
  const topics = unique(rows.map((row) => row.track_subject));
  const modes = unique(rows.map((row) => row.session_mode));
  const chartRows = useMemo(() => {
    const matched = rows.filter((row) => {
      if (chartTopic !== "all" && row.track_subject !== chartTopic) return false;
      if (chartMode !== "all" && row.session_mode !== chartMode) return false;
      return true;
    });
    const recent = windowSize === "all" ? matched : matched.slice(0, windowSize);
    return [...recent].sort(
      (left, right) => new Date(left.created_at).getTime() - new Date(right.created_at).getTime(),
    );
  }, [rows, chartTopic, chartMode, windowSize]);

  const tableRows = useMemo(() => {
    const q = query.trim().toLowerCase();
    return rows.filter((row) => {
      if (tableTopic !== "all" && row.track_subject !== tableTopic) return false;
      if (tableMode !== "all" && row.session_mode !== tableMode) return false;
      if (!q) return true;
      return `${row.track_subject} ${row.session_mode} ${row.coverage_status}`.toLowerCase().includes(q);
    });
  }, [rows, query, tableTopic, tableMode]);
  const pages = Math.max(1, Math.ceil(tableRows.length / PAGE));
  const safePage = Math.min(page, pages - 1);
  const pageRows = tableRows.slice(safePage * PAGE, safePage * PAGE + PAGE);
  const focus = (career?.improvement_areas ?? []).filter((row) => row.concept);
  const visibleFocus = focusAll ? focus : focus.slice(0, 5);
  const level = d.readinessLevel
    ? d.readinessLevelLabel[d.readinessLevel] || d.readinessLevel
    : null;

  return (
    <div className="min-w-0 space-y-3">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <h1 className="text-2xl font-semibold tracking-tight text-ink">Progress</h1>
          <p className="mt-1 text-sm text-ink-soft">Scores and coverage from completed interviews.</p>
          <Link
            to="/readiness"
            className="mt-2 inline-flex rounded-full bg-accent px-3 py-1.5 text-xs font-semibold text-white hover:bg-accent-strong"
          >
            Resume readiness
          </Link>
        </div>
        <ProgressMark />
      </header>

      <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
        <Metric
          title="Career readiness"
          value={d.readinessScore == null ? "—" : `${Math.round(d.readinessScore)}%`}
          ring={d.readinessScore}
          badge={level}
          href="/readiness"
          hrefLabel="View details"
          loading={d.career.isLoading}
          error={d.career.isError}
          onRetry={() => void d.career.refetch()}
          detail={
            career?.career_readiness?.evidence_method ||
            "Evidence strength from assessed concepts. It stays blank until at least two interviews have enough answered questions. It is not a hiring score."
          }
        />
        <Metric
          title="Interviews completed"
          value={d.assessments.isLoading ? "…" : String(d.interviewsTaken)}
          note={d.interviewsThisWeek > 0 ? `+${d.interviewsThisWeek} this week` : undefined}
          loading={d.assessments.isLoading}
          detail="Counts feedback reports on tracks that are not archived. Partial coverage is included. Interviews with no report are not counted. This week uses the report time, for the last seven days."
        />
        <Metric
          title="Overall performance"
          value={d.avgScore == null ? "—" : `${Math.round(d.avgScore)}%`}
          note={
            d.comparableProgress && d.progressLabel
              ? `${d.progressLabel} vs earlier scored interviews`
              : undefined
          }
          loading={d.assessments.isLoading}
          detail={
            d.progressUnavailableNote ||
            "Average of interviews that have a score. A missing score is left out, not treated as zero. The change compares the later half of scored interviews with the earlier half, in points, and only when those interviews are comparable."
          }
        />
        <Metric
          title="Target role readiness"
          value={d.targetRole || "Set your target role"}
          href={d.targetRole ? "/readiness" : "/onboarding"}
          hrefLabel={d.targetRole ? "Open readiness" : "Set your target role"}
          detail={
            d.targetRole
              ? d.readinessSummary || "Readiness uses interview evidence for this role. It is not a hiring prediction."
              : "No target role is saved, so role-specific readiness is not shown."
          }
        />
      </div>

      <div className="grid gap-3 lg:grid-cols-2">
        <section className="rounded-lg border border-line bg-surface p-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-ink">Performance trend</h2>
            <div className="flex flex-wrap gap-1">
              <FilterSelect
                label="Interviews"
                value={String(windowSize)}
                onChange={(value) => setWindowSize(value === "all" ? "all" : (Number(value) as 5 | 10))}
                options={[
                  ["5", "Last 5"],
                  ["10", "Last 10"],
                  ["all", "All"],
                ]}
              />
              <FilterSelect
                label="Topic"
                value={chartTopic}
                onChange={setChartTopic}
                options={[["all", "All topics"], ...topics.map((topic) => [topic, topic] as [string, string])]}
              />
              <FilterSelect
                label="Mode"
                value={chartMode}
                onChange={setChartMode}
                options={[["all", "All modes"], ...modes.map((mode) => [mode, mode] as [string, string])]}
              />
            </div>
          </div>
          <TrendChart
            rows={chartRows}
            emptyMessage={d.assessments.isLoading ? "Loading…" : "Complete interviews to see a trend."}
          />
        </section>

        <section className="rounded-lg border border-line bg-surface p-3" data-testid="progress-competency">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-ink">Competency intelligence</h2>
            <Link to="/readiness" className="text-xs font-semibold text-accent-ink hover:underline">
              View details
            </Link>
          </div>
          <p className="mt-1 text-[11px] text-ink-faint">
            Interview evidence only. Resume claims are separate — missing evidence is not a weakness.
            Career Readiness uses competency strength and evidence confidence, which can differ from these coverage labels.
          </p>
          {d.career.isError ? (
            <p className="mt-3 text-sm text-ink-soft">
              Couldn’t load competency evidence.{" "}
              <button type="button" className="font-semibold text-accent-ink" onClick={() => void d.career.refetch()}>
                Retry
              </button>
            </p>
          ) : (
            <>
              <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-5">
                <Tile
                  label="Strengths"
                  count={groups.strengths.length}
                  active={category === "strengths"}
                  onClick={() => setCategory(category === "strengths" ? null : "strengths")}
                />
                <Tile
                  label="Need improvement"
                  count={groups.improve.length}
                  active={category === "improve"}
                  onClick={() => setCategory(category === "improve" ? null : "improve")}
                />
                <Tile
                  label="Developing"
                  count={groups.developing.length}
                  active={category === "developing"}
                  onClick={() => setCategory(category === "developing" ? null : "developing")}
                />
                <Tile
                  label="Not assessed"
                  count={groups.notAssessed.length}
                  active={category === "not_assessed"}
                  onClick={() => setCategory(category === "not_assessed" ? null : "not_assessed")}
                />
                <Tile
                  label="Unverified claims"
                  count={groups.claims.length}
                  active={category === "claims"}
                  onClick={() => setCategory(category === "claims" ? null : "claims")}
                />
              </div>
              {category && (
                <ul className="prepare-panel mt-3 max-h-40 space-y-1 overflow-y-auto">
                  {groups[category === "not_assessed" ? "notAssessed" : category === "claims" ? "claims" : category]
                    .length === 0 ? (
                    <li className="text-xs text-ink-faint">Nothing in this category.</li>
                  ) : category === "not_assessed" || category === "claims" ? (
                    (category === "not_assessed" ? groups.notAssessed : groups.claims).map((name) => (
                      <li key={name} className="text-sm text-ink">
                        {name}
                        <span className="ml-2 text-[11px] text-ink-faint">
                          {category === "claims" ? "Claim, not assessed" : "Not assessed"}
                        </span>
                      </li>
                    ))
                  ) : (
                    (groups[category] as CareerConceptEvidence[]).map((row) => (
                      <li key={row.concept}>
                        <button
                          type="button"
                          className="text-left text-sm text-ink hover:underline"
                          onClick={() => setEvidence(row)}
                        >
                          {row.concept}
                          <span className="ml-2 text-[11px] text-ink-faint">
                            {[
                              coverageLabel(row.last_coverage),
                              row.times_asked != null ? `${row.times_asked} assessed` : null,
                            ]
                              .filter(Boolean)
                              .join(" · ")}
                          </span>
                        </button>
                      </li>
                    ))
                  )}
                </ul>
              )}
            </>
          )}
        </section>
      </div>

      <div className="grid gap-3 lg:grid-cols-2">
        <div className="space-y-2">
          <div className="flex flex-wrap gap-1">
            <input
              value={query}
              onChange={(event) => {
                setQuery(event.target.value);
                setPage(0);
              }}
              aria-label="Search interviews"
              placeholder="Search interviews"
              className="w-full max-w-xs rounded-full border border-line px-3 py-1 text-sm"
            />
            <FilterSelect
              label="History topic"
              value={tableTopic}
              onChange={(value) => {
                setTableTopic(value);
                setPage(0);
              }}
              options={[["all", "All topics"], ...topics.map((topic) => [topic, topic] as [string, string])]}
            />
            <FilterSelect
              label="History mode"
              value={tableMode}
              onChange={(value) => {
                setTableMode(value);
                setPage(0);
              }}
              options={[["all", "All modes"], ...modes.map((mode) => [mode, mode] as [string, string])]}
            />
          </div>
          <InterviewHistory
            loading={d.assessments.isLoading}
            isError={d.assessments.isError}
            errorMessage={d.assessmentsErrorMessage}
            recent={pageRows}
            onRetry={() => void d.assessments.refetch()}
            viewAllHref="/profile#history"
          />
          {tableRows.length > PAGE && (
            <div className="flex items-center justify-end gap-2 text-sm">
              <button
                type="button"
                disabled={safePage === 0}
                onClick={() => setPage((n) => Math.max(0, n - 1))}
                className="rounded-full border border-line px-3 py-1 disabled:opacity-40"
              >
                Previous
              </button>
              <span className="text-ink-soft">
                {safePage + 1} / {pages}
              </span>
              <button
                type="button"
                disabled={safePage + 1 >= pages}
                onClick={() => setPage((n) => n + 1)}
                className="rounded-full border border-line px-3 py-1 disabled:opacity-40"
              >
                Next
              </button>
            </div>
          )}
        </div>

        <section className="rounded-lg border border-line bg-surface p-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-ink">Focus areas</h2>
            <Link to="/prepare" className="text-xs font-semibold text-accent-ink hover:underline">
              Practice now
            </Link>
          </div>
          {focus.length === 0 ? (
            <p className="mt-3 text-sm text-ink-faint">No demonstrated gaps yet.</p>
          ) : (
            <ul className="mt-2 divide-y divide-line">
              {visibleFocus.map((row) => (
                <li key={row.concept} className="flex flex-wrap items-center justify-between gap-2 py-2">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-ink">{row.concept}</p>
                    <p className="text-[11px] text-ink-faint">
                      {[
                        coverageLabel(row.last_coverage) || "Assessed",
                        row.times_asked != null ? `${row.times_asked} assessments` : null,
                      ]
                        .filter(Boolean)
                        .join(" · ")}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      className="text-xs font-semibold text-accent-ink hover:underline"
                      onClick={() =>
                        a.startRecommended.mutate({ subject: row.concept, track_type: "topic" })
                      }
                    >
                      Practice
                    </button>
                    <button
                      type="button"
                      className="text-xs font-semibold text-ink-soft hover:underline"
                      onClick={() => setEvidence(row)}
                    >
                      View evidence
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
          {focus.length > 5 && (
            <button
              type="button"
              className="mt-2 text-xs font-semibold text-accent-ink hover:underline"
              onClick={() => setFocusAll((value) => !value)}
            >
              {focusAll ? "Show less" : "View all"}
            </button>
          )}
        </section>
      </div>

      {evidence && (
        <div
          className="fixed inset-0 z-40 grid place-items-center bg-ink/40 p-4"
          onClick={() => setEvidence(null)}
        >
          <div
            role="dialog"
            aria-labelledby="progress-evidence-title"
            className="prepare-drawer max-h-[32rem] overflow-hidden bg-surface"
            onClick={(event) => event.stopPropagation()}
          >
            <EvidencePanel
              row={evidence}
              assessments={rows}
              practice={practiceFor(career, evidence.concept)}
              onClose={() => setEvidence(null)}
              onPractice={() => {
                const subject = evidence.concept;
                setEvidence(null);
                a.startRecommended.mutate({ subject, track_type: "topic" });
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
}

function competencyGroups(career: CareerIntelligence | undefined) {
  const gaps = career?.knowledge_gaps;
  const developing = career?.developing?.length
    ? career.developing
    : ((gaps?.needs_improvement ?? []) as CareerConceptEvidence[]);
  const notAssessed = gaps?.not_assessed?.length
    ? gaps.not_assessed
    : (career?.not_yet_assessed ?? []);
  const claims = gaps?.claimed_skills_without_interview?.length
    ? gaps.claimed_skills_without_interview
    : (gaps?.unverified_claims ?? []);
  return {
    strengths: career?.strengths ?? [],
    improve: career?.improvement_areas ?? [],
    developing,
    notAssessed,
    claims,
  };
}

function practiceFor(career: CareerIntelligence | undefined, concept: string) {
  return career?.recommendations?.find(
    (item) => item.topic.toLowerCase() === concept.toLowerCase(),
  )?.practice;
}

function unique(values: string[]) {
  return [...new Set(values.filter(Boolean))];
}

function Metric({
  title,
  value,
  ring,
  badge,
  note,
  href,
  hrefLabel,
  detail,
  loading,
  error,
  onRetry,
}: {
  title: string;
  value: string;
  ring?: number | null;
  badge?: string | null;
  note?: string;
  href?: string;
  hrefLabel?: string;
  detail: string;
  loading?: boolean;
  error?: boolean;
  onRetry?: () => void;
}) {
  return (
    <section className="rounded-lg border border-line bg-surface p-3">
      <div className="flex items-start justify-between gap-2">
        <h2 className="text-xs font-semibold text-ink">{title}</h2>
        {ring !== undefined && <ReadinessRing value={loading ? null : ring ?? null} />}
      </div>
      {error ? (
        <p className="mt-2 text-xs text-ink-soft">
          Couldn’t load this metric.{" "}
          {onRetry && (
            <button type="button" className="font-semibold text-accent-ink" onClick={onRetry}>
              Retry
            </button>
          )}
        </p>
      ) : (
        <p className="mt-1 text-lg font-semibold text-ink">{value}</p>
      )}
      {badge && (
        <p className="mt-1 inline-flex rounded-full bg-highlight/70 px-2 py-0.5 text-[10px] font-semibold text-ink">
          {badge}
        </p>
      )}
      {note && <p className="mt-1 text-[11px] text-accent-ink">{note}</p>}
      <details className="mt-1">
        <summary className="cursor-pointer text-[11px] text-ink-faint">How this is calculated</summary>
        <p className="mt-1 text-[11px] text-ink-soft">{detail}</p>
      </details>
      {href && hrefLabel && (
        <Link to={href} className="mt-1 inline-flex text-[11px] font-semibold text-accent-ink hover:underline">
          {hrefLabel}
        </Link>
      )}
    </section>
  );
}

function ReadinessRing({ value }: { value: number | null }) {
  const r = 16;
  const c = 2 * Math.PI * r;
  const end = value == null ? c : c * (1 - Math.max(0, Math.min(100, value)) / 100);
  return (
    <svg viewBox="0 0 40 40" className="h-10 w-10" aria-hidden="true">
      <circle cx="20" cy="20" r={r} fill="none" className="stroke-line" strokeWidth="4" />
      <circle
        key={value ?? "empty"}
        cx="20"
        cy="20"
        r={r}
        fill="none"
        className="progress-ring stroke-accent"
        strokeWidth="4"
        strokeLinecap="round"
        strokeDasharray={c}
        transform="rotate(-90 20 20)"
        style={{ ["--ring-c" as string]: c, ["--ring-end" as string]: end }}
      />
    </svg>
  );
}

function FilterSelect({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: [string, string][];
  onChange: (value: string) => void;
}) {
  return (
    <select
      aria-label={label}
      value={value}
      onChange={(event) => onChange(event.target.value)}
      className="rounded-full border border-line bg-surface px-2 py-1 text-[11px] text-ink"
    >
      {options.map(([id, text]) => (
        <option key={id} value={id}>
          {text}
        </option>
      ))}
    </select>
  );
}

function Tile({
  label,
  count,
  active,
  onClick,
}: {
  label: string;
  count: number;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      aria-pressed={active}
      onClick={onClick}
      className={`rounded-lg border px-2 py-2 text-left ${
        active ? "border-accent bg-mint" : "border-line bg-page hover:bg-mint/50"
      }`}
    >
      <span className="block text-lg font-semibold text-ink">{count}</span>
      <span className="block text-[10px] font-medium leading-tight text-ink-soft">{label}</span>
    </button>
  );
}

function TrendChart({ rows, emptyMessage }: { rows: AssessmentSummary[]; emptyMessage: string }) {
  const pathRef = useRef<SVGPathElement>(null);
  const [hover, setHover] = useState<number | null>(null);
  const scored = rows.filter((row) => row.overall_score != null);
  const unscored = rows.length - scored.length;
  useEffect(() => {
    const el = pathRef.current;
    if (!el) return;
    const length = el.getTotalLength();
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    el.style.strokeDasharray = `${length}`;
    el.style.transition = "none";
    el.style.strokeDashoffset = reduce ? "0" : `${length}`;
    if (reduce) return;
    const frame = requestAnimationFrame(() => {
      el.style.transition = "stroke-dashoffset 900ms ease-out";
      el.style.strokeDashoffset = "0";
    });
    return () => cancelAnimationFrame(frame);
  }, [scored.length, rows]);

  if (scored.length === 0) {
    return <p className="grid h-40 place-items-center text-sm text-ink-faint">{emptyMessage}</p>;
  }

  const w = 360;
  const h = 150;
  const pad = { t: 12, r: 12, b: 22, l: 28 };
  const innerW = w - pad.l - pad.r;
  const innerH = h - pad.t - pad.b;
  const n = Math.max(scored.length - 1, 1);
  const xAt = (index: number) => pad.l + (index / n) * innerW;
  const yAt = (value: number) => pad.t + innerH - (Math.max(0, Math.min(100, value)) / 100) * innerH;
  const d = scored
    .map((row, index) => `${index === 0 ? "M" : "L"} ${xAt(index).toFixed(1)} ${yAt(row.overall_score!).toFixed(1)}`)
    .join(" ");
  const active = hover != null ? scored[hover] : null;

  return (
    <div>
      <div className="relative">
        <svg viewBox={`0 0 ${w} ${h}`} className="h-40 w-full" role="img" aria-label="Interview score trend">
          {[0, 50, 100].map((tick) => (
            <g key={tick}>
              <line x1={pad.l} x2={w - pad.r} y1={yAt(tick)} y2={yAt(tick)} className="stroke-line" />
              <text x={pad.l - 4} y={yAt(tick) + 3} textAnchor="end" className="fill-ink-faint" fontSize="9">
                {tick}
              </text>
            </g>
          ))}
          <path ref={pathRef} d={d} fill="none" className="stroke-accent" strokeWidth="2" />
          {scored.map((row, index) => {
            const complete = row.coverage_status?.toUpperCase() === "COMPLETE";
            return (
              <g key={row.report_id}>
                <circle
                  cx={xAt(index)}
                  cy={yAt(row.overall_score!)}
                  r="7"
                  fill="transparent"
                  onMouseEnter={() => setHover(index)}
                  onMouseLeave={() => setHover(null)}
                  onFocus={() => setHover(index)}
                  onBlur={() => setHover(null)}
                  tabIndex={0}
                  role="button"
                  aria-label={`${row.track_subject} ${Math.round(row.overall_score!)} percent`}
                />
                <circle
                  cx={xAt(index)}
                  cy={yAt(row.overall_score!)}
                  r="3.5"
                  className={complete ? "fill-accent" : "fill-surface stroke-accent"}
                  strokeWidth={complete ? 0 : 1.5}
                />
              </g>
            );
          })}
        </svg>
        {active && (
          <div className="absolute top-0 right-0 max-w-[14rem] rounded-md border border-line bg-surface p-2 text-[11px] text-ink shadow-card">
            <p className="font-semibold">{active.track_subject}</p>
            <p>{formatDate(active.created_at)}</p>
            <p>Score: {Math.round(active.overall_score!)}%</p>
            <p>
              Questions:{" "}
              {active.length_policy_version === "v1"
                ? `${active.questions_attempted} answered`
                : `${active.questions_attempted}/${active.max_turns}`}
            </p>
            <p>Coverage: {interviewCoverage(active.coverage_status)}</p>
            <p>Mode: {active.session_mode}</p>
            <Link
              to={`/tracks/${active.track_id}/report/${active.session_id}`}
              className="font-semibold text-accent-ink hover:underline"
            >
              View report
            </Link>
          </div>
        )}
      </div>
      <p className="mt-1 text-[11px] text-ink-faint">
        Filled points are complete coverage. Open points are partial or minimal.
        {unscored > 0 ? ` ${unscored} in this view have no score and are not plotted as zero.` : ""}
      </p>
    </div>
  );
}

function EvidencePanel({
  row,
  assessments,
  practice,
  onClose,
  onPractice,
}: {
  row: CareerConceptEvidence;
  assessments: AssessmentSummary[];
  practice?: string;
  onClose: () => void;
  onPractice: () => void;
}) {
  const turns = row.evidence ?? [];
  return (
    <div className="max-h-[inherit] overflow-y-auto p-4">
      <div className="flex items-start justify-between gap-3">
        <h2 id="progress-evidence-title" className="text-base font-semibold text-ink">
          {row.concept}
        </h2>
        <button type="button" onClick={onClose} className="text-xs font-semibold text-ink-soft">
          Close
        </button>
      </div>
      <p className="mt-1 text-[11px] text-ink-faint">
        From interview assessments. This is not a resume claim.
      </p>
      <p className="mt-2 text-sm text-ink">
        {[coverageLabel(row.last_coverage), row.times_asked != null ? `${row.times_asked} assessments` : null]
          .filter(Boolean)
          .join(" · ") || "Assessed"}
      </p>
      {turns.length === 0 ? (
        <p className="mt-3 text-sm text-ink-soft">No turn-level evidence is stored for this topic.</p>
      ) : (
        <ul className="mt-3 space-y-2">
          {turns.map((turn, index) => {
            const report = assessments.find((item) => item.session_id === turn.session_id);
            return (
              <li key={`${turn.session_id}-${turn.turn_index}-${index}`} className="text-sm text-ink">
                <p>
                  {report?.track_subject || "Interview"}
                  {turn.turn_index != null ? ` · question ${turn.turn_index + 1}` : ""}
                  {report ? ` · ${formatDate(report.created_at)}` : ""}
                </p>
                <p className="text-xs text-ink-soft">Outcome: {coverageLabel(turn.coverage) || "Recorded"}</p>
                {report && (
                  <Link
                    to={`/tracks/${report.track_id}/report/${report.session_id}`}
                    className="text-xs font-semibold text-accent-ink hover:underline"
                  >
                    View report
                  </Link>
                )}
              </li>
            );
          })}
        </ul>
      )}
      {practice && <p className="mt-3 text-sm text-ink-soft">Recommended practice: {practice}</p>}
      <button
        type="button"
        onClick={onPractice}
        className="mt-3 rounded-full bg-accent px-3 py-1.5 text-xs font-semibold text-white"
      >
        Practice
      </button>
    </div>
  );
}

function ProgressMark() {
  return (
    <svg viewBox="0 0 220 88" className="h-20 w-48" aria-hidden="true">
      <rect x="28" y="28" width="28" height="40" rx="4" className="prepare-bar fill-mint stroke-accent" strokeWidth="1.4" />
      <rect
        x="68"
        y="28"
        width="28"
        height="40"
        rx="4"
        className="prepare-bar fill-mint stroke-accent"
        strokeWidth="1.4"
        style={{ animationDelay: "0.4s" }}
      />
      <rect
        x="108"
        y="28"
        width="28"
        height="40"
        rx="4"
        className="prepare-bar fill-highlight/70 stroke-accent"
        strokeWidth="1.4"
        style={{ animationDelay: "0.8s" }}
      />
      <circle cx="176" cy="36" r="16" className="fill-highlight" />
      <path d="M176 28 v16 M168 36 h16" className="stroke-ink" strokeWidth="1.4" />
    </svg>
  );
}
