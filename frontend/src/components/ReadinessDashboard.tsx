import { useEffect, useRef, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "../context/AuthContext";
import {
  api,
  type CareerAssessment,
  type CareerIntelligence,
  type Competency,
  type AssessmentFocus,
  type Track,
  type ProjectIntelligence,
} from "../lib/api";
import StartInterviewModal from "./StartInterviewModal";
import ProgressRing from "./ui/ProgressRing";

const button =
  "inline-flex min-h-11 items-center justify-center rounded-xl bg-[#166534] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#14532d] active:scale-[0.98] disabled:opacity-50 motion-reduce:transition-none motion-reduce:active:scale-100";
const input =
  "mt-1 block w-full min-w-0 rounded-xl border border-stone-300 bg-white p-2.5 font-normal";
const card =
  "min-w-0 w-full rounded-2xl border border-[#E5E7EB] bg-white p-4 shadow-[0_8px_24px_rgba(17,24,39,0.04)] sm:p-5";
const link = "font-semibold text-[#166534] underline underline-offset-4";
const nav =
  "flex min-h-14 min-w-0 items-center gap-3 rounded-2xl border border-[#E5E7EB] bg-white px-3 py-3 text-left text-[15px] font-semibold shadow-[0_6px_16px_rgba(17,24,39,0.04)] transition hover:border-[#166534] active:scale-[0.99] motion-reduce:transition-none motion-reduce:active:scale-100";
const sections = { technical: "Technical", practical: "Practical", professional: "Professional" };
const levelLabel: Record<string, string> = {
  insufficient_evidence: "Insufficient evidence",
  early: "Early signal",
  building: "Building",
  developing: "Developing",
  needs_focused_practice: "Needs focus",
  strong_evidence: "Strong preparation",
};

function tone(state: string) {
  if (state === "Demonstrated strength" || state === "Demonstrated" || state === "Strong preparation") return "bg-[#F0FDF4] text-[#166534]";
  if (state === "Developing" || state === "Insufficient evidence") return "bg-[#FEF9C3] text-[#111827]";
  if (state === "Needs improvement" || state === "Gaps with evidence") return "bg-rose-50 text-rose-800";
  return "bg-stone-100 text-stone-600";
}

function strengthBar(item: Competency) {
  if (item.strength == null || item.state === "Not assessed") return null;
  const fill = item.state === "Demonstrated strength" ? "bg-[#166534]" : item.state === "Needs improvement" ? "bg-rose-500" : "bg-[#FACC15]";
  return (
    <span className="mt-2 block h-2 overflow-hidden rounded-full bg-stone-100">
      <span className={`block h-full rounded-full ${fill}`} style={{ width: `${Math.max(0, Math.min(100, item.strength))}%` }} />
    </span>
  );
}

function Glyph({ path }: { path: string }) {
  return (
    <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path d={path} strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function Icon({ children, yellow = true }: { children: ReactNode; yellow?: boolean }) {
  return (
    <span
      className={`grid h-9 w-9 shrink-0 place-items-center rounded-xl ${yellow ? "bg-[#FEF9C3] text-[#166534]" : "bg-green-50 text-[#166534]"}`}
      aria-hidden="true"
    >
      {children}
    </span>
  );
}

function formatDate(value: string | null | undefined) {
  if (!value) return "Date unknown";
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? "Date unknown" : parsed.toLocaleDateString();
}

function TargetEditor({ data }: { data: CareerAssessment }) {
  const { user } = useAuth();
  const cache = useQueryClient();
  const editor = useRef<HTMLDetailsElement>(null);
  const [role, setRole] = useState(data.role);
  const [description, setDescription] = useState("");
  const [requirements, setRequirements] = useState(data.requirements.join("\n"));
  const [preferred, setPreferred] = useState((data.preferred ?? []).join("\n"));
  const suggest = useMutation({
    mutationFn: () =>
      api<{ requirements: string[]; preferred?: string[]; categories?: Record<string, string> }>(
        "/me/career-intelligence/suggest",
        { method: "POST", body: JSON.stringify({ role, description }) },
      ),
    onSuccess: (result) => {
      setRequirements(result.requirements.join("\n"));
      setPreferred((result.preferred ?? []).join("\n"));
    },
  });
  const save = useMutation({
    mutationFn: () =>
      api("/me/career-intelligence/target", {
        method: "PUT",
        headers: user?.id ? { "X-Expected-Account": user.id } : undefined,
        body: JSON.stringify({
          role,
          preferred: preferred.split("\n").filter(Boolean),
          requirements: requirements.split("\n").filter(Boolean),
        }),
      }),
    onSuccess: async () => {
      await cache.invalidateQueries({ queryKey: ["career-intelligence"] });
      setDescription("");
      if (editor.current) editor.current.open = false;
    },
  });
  return (
    <details ref={editor} className="group">
      <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-3">
        <span>
          <span className="block text-xs font-semibold uppercase tracking-wider text-[#166534]">Target role</span>
          <strong className="text-xl">{data.role || "Choose a role"}</strong>
        </span>
        <span className="rounded-xl border border-[#166534] px-3 py-2 font-semibold text-[#166534]">Edit requirements</span>
      </summary>
      <fieldset disabled={suggest.isPending || save.isPending} className="mt-4 grid min-w-0 gap-3">
        <label>
          Role
          <input className={input} maxLength={120} value={role} onChange={(e) => setRole(e.target.value)} />
        </label>
        <label>
          Job description (optional)
          <textarea
            className={input}
            rows={3}
            maxLength={20000}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
        </label>
        <p className="text-xs text-stone-600">
          Replace the draft with keyword matches or a role template. Review before saving. The description is discarded.
        </p>
        <button type="button" className={link + " justify-self-start"} onClick={() => suggest.mutate()}>
          {suggest.isPending ? "Looking for skills…" : "Suggest requirements"}
        </button>
        {suggest.isSuccess && !suggest.data.requirements.length && !suggest.data.preferred?.length && (
          <p role="status">No matches. Enter requirements manually.</p>
        )}
        <label>
          Requirements, one per line
          <textarea className={input} rows={5} value={requirements} onChange={(e) => setRequirements(e.target.value)} />
        </label>
        {Boolean(data.goal_skills?.length) && (
          <p className="text-xs text-stone-600">
            Your career goals include {data.goal_skills?.join(", ")}.{" "}
            <button
              type="button"
              className={link}
              onClick={() => {
                const current = requirements
                  .split("\n")
                  .map((line) => line.trim())
                  .filter(Boolean);
                const extra = (data.goal_skills ?? []).filter(
                  (skill) => !current.some((item) => item.toLowerCase() === skill.toLowerCase()),
                );
                setRequirements([...current, ...extra].join("\n"));
              }}
            >
              Add goal skills to the draft
            </button>
          </p>
        )}
        {suggest.data?.categories && (
          <p className="text-xs text-stone-600">
            {Object.entries(suggest.data.categories)
              .map(([name, category]) => `${name}: ${category}`)
              .join(" · ")}
          </p>
        )}
        <label>
          Preferred requirements, one per line
          <textarea className={input} rows={3} value={preferred} onChange={(e) => setPreferred(e.target.value)} />
        </label>
        <button type="button" className={button} onClick={() => save.mutate()}>
          {save.isPending ? "Saving…" : "Save role and requirements"}
        </button>
        {(suggest.error || save.error) && <p role="alert">{(save.error || suggest.error)?.message}</p>}
      </fieldset>
    </details>
  );
}

function Evidence({ item, launch }: { item: Competency; launch: (item: AssessmentFocus) => void }) {
  const [expanded, setExpanded] = useState(false);
  return (
    <details
      onToggle={(event) => setExpanded(event.currentTarget.open)}
      className="scroll-mt-24 rounded-xl border border-stone-100"
    >
      <summary className="cursor-pointer px-3 py-2 hover:bg-[#F0FDF4]">
        <span className="flex min-w-0 items-center justify-between gap-2">
          <span className="min-w-0 flex-1">
            <span className="block break-words text-[15px] font-semibold text-[#111827]">{item.name}</span>
            <span className="text-sm text-stone-600">
              {sections[item.domain]}
              {item.required ? " · Role" : ""}
            </span>
          </span>
          <span className={`shrink-0 rounded-full px-2.5 py-1 text-sm ${tone(item.state)}`}>{item.state}</span>
        </span>
        {strengthBar(item)}
      </summary>
      <div className="space-y-2 border-t border-stone-100 bg-stone-50 px-3 py-3 leading-relaxed">
        <div className="flex flex-wrap gap-x-5 font-semibold">
          <span>Answer strength {item.strength == null ? "—" : item.strength + "/100"}</span>
          <span>Evidence confidence · {item.confidence ?? "—"}</span>
          <span>{item.reliable ? "Reliable enough to classify" : "Not reliable enough to classify"}</span>
        </div>
        {item.strength != null && item.state !== "Not assessed" && (
          <span className="block h-2 overflow-hidden rounded-full bg-white">
            <span
              className="block h-full rounded-full bg-[#166534] motion-safe:transition-all motion-safe:duration-500"
              style={{ width: `${Math.max(0, Math.min(100, item.strength))}%` }}
            />
          </span>
        )}
        {item.verification && <p>{item.verification}. Documentation and claims are separate.</p>}
        {item.criteria && <p>Criteria · {item.criteria}</p>}
        <p>
          {item.category && (
            <strong>
              {item.preferred ? "Preferred" : "Required"} / {item.category}.{" "}
            </strong>
          )}
          {item.reason}
        </p>
        <p className="font-medium">{item.next}</p>
        {item.assessable === false ? (
          <Link className={link} to="/prepare#profile">
            Review profile documentation
          </Link>
        ) : (
          <button type="button" className={link} onClick={() => launch(item)}>
            {item.evidence.length ? "Reassess" : "Assess"} {item.name}
          </button>
        )}
        {expanded &&
          item.evidence
            .slice()
            .reverse()
            .map((row) => (
              <div key={row.turn_id} className="rounded-lg border border-stone-200 bg-white p-3">
                <p className="text-xs text-stone-600">
                  {formatDate(row.date)} · {row.source} ·{" "}
                  {row.difficulty ?? "Difficulty unknown"} ·{" "}
                  {row.support ?? (row.assisted == null ? "Help unknown" : row.assisted ? "Assisted" : "Independent")}
                </p>
                <p className="my-1">{row.question}</p>
                <strong className="capitalize">{row.result}</strong>
                {!!row.strengths.length && <p>Shown · {row.strengths.join(" · ")}</p>}
                {!!row.gaps.length && <p>Missed · {row.gaps.join(" · ")}</p>}
                <p className="mt-1 text-xs text-stone-600">
                  Session {row.session_id} · Question {row.turn_id}
                </p>
              </div>
            ))}
      </div>
    </details>
  );
}

function PriorityRow({
  item,
  onReview,
  launch,
}: {
  item: Competency;
  onReview: (state: string) => void;
  launch: (item: AssessmentFocus) => void;
}) {
  const [open, setOpen] = useState(false);
  return (
    <div className="rounded-xl border border-[#E5E7EB] bg-white">
      <div className="flex items-center gap-3 px-3 py-3">
        <button
          type="button"
          aria-expanded={open}
          onClick={() => setOpen((value) => !value)}
          className="flex min-w-0 flex-1 items-center gap-3 text-left"
        >
          <Icon>
            <Glyph path="M12 9v4m0 4h.01M10.3 4.7 2.6 18a2 2 0 0 0 1.7 3h15.4a2 2 0 0 0 1.7-3L13.7 4.7a2 2 0 0 0-3.4 0Z" />
          </Icon>
          <span className="min-w-0 flex-1">
            <span className="block break-words text-[15px] font-semibold text-[#111827]">{item.name}</span>
            <span className="mt-0.5 block truncate text-sm text-stone-600">{item.reason}</span>
          </span>
          <span className={`hidden shrink-0 rounded-full px-2.5 py-1 text-sm sm:inline ${tone(item.state)}`}>{item.state}</span>
        </button>
        {item.assessable === false ? (
          <Link className="shrink-0 rounded-lg border border-[#166534] px-2.5 py-1.5 text-sm font-semibold text-[#166534]" to="/prepare#profile">
            Review
          </Link>
        ) : (
          <button
            type="button"
            className="shrink-0 rounded-lg border border-[#166534] px-2.5 py-1.5 text-sm font-semibold text-[#166534]"
            onClick={() => launch(item)}
          >
            Assess
          </button>
        )}
      </div>
      {open && (
        <div className="space-y-2 border-t border-[#E5E7EB] px-3 py-3 text-[15px]">
          <span className={`inline-flex rounded-full px-2.5 py-1 text-sm sm:hidden ${tone(item.state)}`}>{item.state}</span>
          <p>{item.next}</p>
          {item.criteria && <p className="text-sm text-stone-600">Criteria · {item.criteria}</p>}
          {item.evidence[0] && <p className="text-sm text-stone-600">{item.evidence[0].question}</p>}
          <button type="button" className={link} onClick={() => onReview(item.state)}>
            Review evidence
          </button>
        </div>
      )}
    </div>
  );
}

function ActionButton({
  action,
  launch,
}: {
  action: CareerAssessment["actions"][number];
  launch: (item: AssessmentFocus) => void;
}) {
  if (action.domain === "profile") {
    return (
      <Link className={link} to="/prepare#profile">
        Review profile
      </Link>
    );
  }
  if (action.domain === "project") {
    return (
      <Link className={link} to="/prepare#defence">
        Prepare project defence
      </Link>
    );
  }
  const domain = action.domain;
  return (
    <button type="button" className={link + " mt-2"} onClick={() => launch({ name: action.name, domain })}>
      Assess {action.name} →
    </button>
  );
}

function evidenceBasis(basis: CareerIntelligence["recommendations"][number]["evidence_basis"]) {
  if (!basis) return null;
  if (typeof basis === "string") return basis;
  return [basis.kind, basis.source, basis.project]
    .filter((part): part is string => typeof part === "string" && Boolean(part))
    .map((part) => part.replaceAll("_", " "))
    .join(" · ");
}

export default function ReadinessDashboard({
  data,
  career,
  projects,
  tracks,
  defend,
  readiness,
  claimed = [],
  onPracticeWeak,
}: {
  data: CareerAssessment;
  career?: CareerIntelligence;
  projects?: ProjectIntelligence | null;
  tracks: Track[];
  defend: (track: Track) => void;
  readiness?: {
    level?: string;
    summary?: string;
    target_role?: string | null;
    evidence_index?: number | null;
    evidence_method?: string | null;
  };
  claimed?: string[];
  onPracticeWeak?: () => void;
}) {
  const [filter, setFilter] = useState("");
  const [domain, setDomain] = useState<keyof typeof sections>("technical");
  const [focus, setFocus] = useState<AssessmentFocus | null>(null);
  const [trackId, setTrackId] = useState("");
  const [all, setAll] = useState(false);
  const [allSteps, setAllSteps] = useState(false);
  const [allPriorities, setAllPriorities] = useState(false);
  const [allSkills, setAllSkills] = useState(false);
  const [allProjects, setAllProjects] = useState(false);
  const [allWorkplace, setAllWorkplace] = useState(false);
  const [allHistory, setAllHistory] = useState(false);
  const assess = useRef<HTMLElement>(null);
  const plan = useRef<HTMLElement>(null);
  const active = tracks.filter(
    (t) => !t.archived && !t.recovery && (!t.brief_status || t.brief_status === "ready"),
  );
  const track = active.find((t) => t.id === trackId) ?? active[0];
  const visible = data.competencies.filter((c) =>
    filter ? (filter === "role" ? c.required || c.preferred : c.state === filter) : c.domain === domain,
  );
  const listed = filter ? visible : visible.filter((c) => c.state !== "Not assessed");
  const pending = filter ? [] : visible.filter((c) => c.state === "Not assessed");
  const workplace = data.competencies.filter((item) => item.domain !== "technical");
  const workplaceOpen = workplace.filter((item) => item.state !== "Not assessed");
  const workplaceLater = workplace.filter((item) => item.state === "Not assessed");
  const roadmap = allSteps ? data.actions : data.actions.slice(0, 4);
  const priorities = data.competencies.filter((c) => c.state === "Needs improvement" || c.state === "Insufficient evidence");
  const priorityRows = allPriorities ? priorities : priorities.slice(0, 5);
  const skillRows = allSkills || filter ? listed : listed.slice(0, 4);
  const workplaceRows = allWorkplace ? workplaceOpen : workplaceOpen.slice(0, 4);
  const historyRows = allHistory ? data.history : data.history.slice(0, 4);
  const next = data.actions[0];
  const projectRows = [
    ...(projects?.projects ?? []).map((item) => ({
      kind: "project" as const,
      title: item.name || "Untitled project",
      status: item.documentation_status,
      tech: Array.isArray(item.technologies) ? item.technologies.join(", ") : item.technologies,
      contribution: item.contribution,
      scope: item.architecture,
      outcome: item.outcomes,
      gaps: item.documentation_gaps,
      clarify: item.needs_clarification,
      details: null as Record<string, string> | null,
    })),
    ...(projects?.internships ?? []).map((item) => ({
      kind: "internship" as const,
      title: item.title || "Internship",
      status: item.documentation_status,
      tech: null as string | null,
      contribution: null as string | null,
      scope: null as string | null,
      outcome: null as string | null,
      gaps: item.documentation_gaps,
      clarify: undefined as string[] | undefined,
      details: item.details ?? null,
    })),
  ];
  const projectCards = allProjects ? projectRows : projectRows.slice(0, 4);
  const actionRows = all ? data.actions : data.actions.slice(0, 4);

  useEffect(() => {
    if (window.location.hash === "#assess") assess.current?.scrollIntoView();
  }, []);

  function launch(item: AssessmentFocus) {
    if (!track) {
      assess.current?.scrollIntoView();
      return;
    }
    setFocus({ name: item.name, domain: item.domain });
  }
  function show(state: string) {
    setFilter(state);
    assess.current?.scrollIntoView({ block: "start" });
  }

  const counts = [
    ["Demonstrated strength", "Demonstrated strengths"],
    ["Developing", "Developing"],
    ["Needs improvement", "Needs improvement"],
    ["Insufficient evidence", "Insufficient evidence"],
    ["Not assessed", "Unassessed"],
  ] as const;

  return (
    <div className="space-y-4 text-[15px] leading-relaxed text-[#111827] [&_button]:cursor-pointer [&_summary]:cursor-pointer" data-testid="career-intelligence">
      <section className={card}>
        <div className="grid items-center gap-4 lg:grid-cols-[minmax(180px,220px)_minmax(0,1fr)_minmax(160px,220px)]">
          <div className="flex min-w-0 items-center gap-3">
            {readiness?.evidence_index != null ? (
              <ProgressRing value={readiness.evidence_index} label="Evidence index" size="lg" />
            ) : (
              <div className="grid h-28 w-28 shrink-0 place-items-center rounded-full border border-[#E5E7EB] text-sm text-stone-500">
                No index
              </div>
            )}
            <div className="min-w-0">
              <p className="text-sm font-semibold text-[#166534]">Career Readiness</p>
              <p className="text-lg font-semibold">{readiness?.level ? levelLabel[readiness.level] || readiness.level : "Not assessed"}</p>
              <p className="break-words text-sm text-stone-600">{data.role || readiness?.target_role || "No target role yet"}</p>
            </div>
          </div>
          <div className="min-w-0">
            <p className="text-sm font-semibold text-[#166534]">Assessment summary</p>
            {readiness?.summary && <p className="mt-1 text-[15px] text-stone-600">{readiness.summary}</p>}
            {readiness?.evidence_index != null && (
              <p className="mt-1 text-sm text-stone-600">
                Evidence index {readiness.evidence_index}/100
                {readiness.evidence_method ? ` · ${readiness.evidence_method}` : ""}
              </p>
            )}
            <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3 xl:grid-cols-5">
              {counts.map(([state, label]) => (
                <button
                  key={state}
                  type="button"
                  onClick={() => show(state)}
                  className={`min-w-0 rounded-xl px-3 py-2 text-left ${tone(state)}`}
                >
                  <span className="block text-sm font-medium">{label}</span>
                  <strong className="text-xl tabular-nums">{data.counts[state] ?? 0}</strong>
                </button>
              ))}
            </div>
          </div>
          <svg viewBox="0 0 180 88" className="mx-auto h-20 w-full max-w-[220px]" aria-hidden="true">
            <path d="M12 64c28-36 42 8 70-12s36 16 86-28" fill="none" stroke="#166534" strokeWidth="3" />
            <path d="M12 64c28-36 42 8 70-12s36 16 86-28v40H12z" fill="#F0FDF4" />
            <circle cx="12" cy="64" r="6" fill="#166534" />
            <circle cx="82" cy="52" r="6" fill="#FACC15" />
            <circle cx="168" cy="24" r="6" fill="#166534" />
            <path d="M168 18v-8l8 4z" fill="#FACC15" />
          </svg>
        </div>
      </section>

      {(next || career?.next_actions?.[0]) && (
        <section
          className="flex flex-col gap-3 rounded-2xl border border-[#FACC15] bg-[#FEF9C3] p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5"
          data-testid="career-preparation-loop"
        >
          <div className="flex min-w-0 items-start gap-3">
            <Icon>
              <Glyph path="M12 19V5M6 11l6-6 6 6" />
            </Icon>
            <div className="min-w-0">
              <p className="text-sm font-semibold uppercase tracking-wide text-stone-700">Next recommended step</p>
              <p className="break-words text-base font-semibold">{next?.objective || next?.name || career?.next_actions?.[0]?.title}</p>
              <p className="break-words text-[15px] text-stone-700">{next?.reason || career?.next_actions?.[0]?.reason}</p>
            </div>
          </div>
          {!next && career?.next_actions?.[0]?.kind === "practice_weak" && onPracticeWeak ? (
            <button type="button" className={button} onClick={onPracticeWeak}>
              {career.next_actions[0].action_label || career.next_actions[0].title}
            </button>
          ) : !next && career?.next_actions?.[0] ? (
            <Link className={button} to={career.next_actions[0].href || "/readiness"}>
              {career.next_actions[0].action_label || career.next_actions[0].title}
            </Link>
          ) : next?.domain === "profile" ? (
            <Link className={button} to="/prepare#profile">
              Review profile
            </Link>
          ) : next?.domain === "project" ? (
            <Link className={button} to="/prepare#defence">
              Prepare project defence
            </Link>
          ) : next ? (
            <button
              type="button"
              className={button}
              onClick={() => launch({ name: next.name, domain: next.domain as AssessmentFocus["domain"] })}
            >
              Assess {next.name} →
            </button>
          ) : null}
        </section>
      )}

      <div className="grid grid-cols-2 gap-2 lg:grid-cols-4">
        <button
          type="button"
          onClick={() => assess.current?.scrollIntoView({ block: "start" })}
          className="flex min-h-14 min-w-0 items-center gap-3 rounded-2xl border border-[#166534] bg-[#166534] px-3 py-3 text-left text-[15px] font-semibold text-white shadow-[0_6px_16px_rgba(17,24,39,0.04)] transition hover:bg-[#14532d] active:scale-[0.99] motion-reduce:transition-none motion-reduce:active:scale-100"
        >
          <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-white/15 text-white" aria-hidden="true">
            <Glyph path="M4 19V5m0 14h16M8 15l3-4 3 2 4-6" />
          </span>
          <span className="min-w-0 break-words">Practice and Assess</span>
        </button>
        <button
          type="button"
          disabled={!track}
          onClick={() => track && defend(track)}
          className={nav + " disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:border-[#E5E7EB]"}
        >
          <Icon>
            <Glyph path="M4 7h16v12H4zM8 7V5h8v2" />
          </Icon>
          <span className="min-w-0 break-words">
            Defend My Projects
            {!track && (
              <span className="block text-xs font-normal text-stone-500">
                Create a ready track first
              </span>
            )}
          </span>
        </button>
        <button
          type="button"
          onClick={() => show("Needs improvement")}
          className={nav}
        >
          <Icon>
            <Glyph path="M12 9v4m0 4h.01M10.3 4.7 2.6 18a2 2 0 0 0 1.7 3h15.4a2 2 0 0 0 1.7-3L13.7 4.7a2 2 0 0 0-3.4 0Z" />
          </Icon>
          <span className="min-w-0 break-words">View Weaknesses</span>
        </button>
        <button
          type="button"
          onClick={() => plan.current?.scrollIntoView({ block: "start" })}
          className={nav}
        >
          <Icon>
            <Glyph path="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01" />
          </Icon>
          <span className="min-w-0 break-words">Action Plan</span>
        </button>
      </div>

      <div className="grid grid-cols-1 items-start gap-4 lg:grid-cols-2">
        <section className={card}>
          <h2 className="text-lg font-semibold">Priority areas for improvement</h2>
          <p className="mt-1 text-sm text-stone-600">Key topics based on your current evidence.</p>
          {!priorities.length && <p className="mt-3 text-stone-600">No improvement priority is recorded yet.</p>}
          <div className="mt-3 space-y-2">
            {priorityRows.map((item) => (
              <PriorityRow key={item.domain + item.name} item={item} onReview={show} launch={launch} />
            ))}
          </div>
          {priorities.length > 5 && (
            <button type="button" className={link + " mt-3"} onClick={() => setAllPriorities(!allPriorities)}>
              {allPriorities ? "Show fewer" : "View all (" + priorities.length + ")"}
            </button>
          )}
        </section>

        <section ref={assess} id="assess" className={card + " scroll-mt-24"} data-testid="competency-overview">
          <h2 className="text-lg font-semibold">Competency intelligence</h2>
          <p className="mt-1 text-sm text-stone-600">Overview from interview evidence.</p>
          {!career?.assessment && (
            <div className="mb-3 grid gap-2 sm:grid-cols-2">
              <div data-testid="competency-strengths">
                <p className="text-sm font-semibold text-[#166534]">Demonstrated strengths</p>
                <p className="mt-1 text-sm text-stone-600">{(career?.strengths ?? []).map((row) => row.concept).join(", ") || "None yet"}</p>
              </div>
              <div data-testid="competency-improve">
                <p className="text-sm font-semibold text-rose-800">Areas requiring improvement</p>
                <p className="mt-1 text-sm text-stone-600">{(career?.improvement_areas ?? []).map((row) => row.concept).join(", ") || "None yet"}</p>
              </div>
              <div data-testid="competency-partial">
                <p className="text-sm font-semibold text-stone-800">Developing</p>
                <p className="mt-1 text-sm text-stone-600">{(career?.developing ?? []).map((row) => row.concept).join(", ") || "None yet"}</p>
              </div>
              <div data-testid="competency-not-assessed">
                <p className="text-sm font-semibold text-stone-600">Not yet assessed</p>
                <p className="mt-1 text-sm text-stone-600">
                  {(career?.knowledge_gaps?.not_assessed?.length ? career.knowledge_gaps.not_assessed : career?.not_yet_assessed ?? []).join(", ") || "None yet"}
                </p>
              </div>
              <div data-testid="competency-claims">
                <p className="text-sm font-semibold text-stone-600">Claims not yet demonstrated</p>
                <p className="mt-1 text-sm text-stone-600">{claimed.join(", ") || "None yet"}</p>
              </div>
              {career?.knowledge_gaps?.policy?.note && (
                <p className="text-sm text-stone-500 sm:col-span-2" data-testid="competency-policy">
                  {career.knowledge_gaps.policy.note}
                </p>
              )}
            </div>
          )}
          <div className="my-3 flex flex-wrap gap-2">
            {(Object.keys(sections) as (keyof typeof sections)[]).map((id) => (
              <button
                key={id}
                type="button"
                aria-pressed={!filter && domain === id}
                onClick={() => {
                  setFilter("");
                  setDomain(id);
                }}
                className="min-h-11 rounded-xl border border-stone-200 px-3 py-2 font-medium aria-pressed:border-[#166534] aria-pressed:bg-[#166534] aria-pressed:text-white"
              >
                {sections[id]}
              </button>
            ))}
          </div>
          {filter && (
            <button type="button" className={link} onClick={() => setFilter("")}>
              {filter === "role" ? "Role requirements" : filter} ×
            </button>
          )}
          {track ? (
            <label className="my-3 block text-sm font-medium">
              Interview track for assessments
              <select className={input + " text-sm"} value={track.id} onChange={(e) => setTrackId(e.target.value)}>
                {active.map((t) => (
                  <option value={t.id} key={t.id}>
                    {t.subject}
                  </option>
                ))}
              </select>
            </label>
          ) : (
            <Link className={link + " block py-3"} to="/tracks">
              Create a track to start assessing skills
            </Link>
          )}
          <details className="mb-2 text-sm text-stone-600">
            <summary className="font-semibold text-stone-700">How to assess a skill</summary>
            <p className="mt-1">
              Expand a skill to see the evidence and start a fresh question. Practical tasks assess reasoning and code
              review without execution.
            </p>
          </details>
          {!visible.length && (
            <p className="py-4">No matching competencies. Add role requirements or complete a track interview.</p>
          )}
          <div className="space-y-2">
            {skillRows.map((item) => (
              <Evidence key={item.domain + item.name} item={item} launch={launch} />
            ))}
          </div>
          {!filter && listed.length > 4 && (
            <button type="button" className={link + " mt-3"} onClick={() => setAllSkills(!allSkills)}>
              {allSkills ? "Show fewer" : "View all (" + listed.length + ")"}
            </button>
          )}
          {!!pending.length && (
            <details className="mt-3 rounded-xl border border-stone-200 px-3 py-2">
              <summary className="cursor-pointer font-semibold text-stone-700">
                Not assessed ({pending.length})
              </summary>
              <div className="mt-2 space-y-2">
                {pending.map((item) => (
                  <Evidence key={item.domain + item.name} item={item} launch={launch} />
                ))}
              </div>
            </details>
          )}
          {!!claimed.length && (
            <div className="mt-4 rounded-xl bg-stone-50 p-3">
              <p className="text-sm font-semibold uppercase tracking-wide text-stone-500">
                Resume claims not yet demonstrated
              </p>
              <p className="mt-1 text-stone-700">{claimed.join(", ")}</p>
              <p className="mt-1 text-sm text-stone-500">These claims are not independently verified evidence.</p>
            </div>
          )}
          <details className="mt-4 text-sm leading-relaxed text-stone-600">
            <summary className="font-semibold">How to read the evidence</summary>
            <p>
              Strength summarizes graded answers. Confidence reflects repeated, recent, independent evidence and
              consistency. Role coverage includes assessed weaknesses. Preparation tasks track practice only.
            </p>
          </details>
        </section>
      </div>

      <section className={card}>
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0">
            <h2 className="text-lg font-semibold">Personalized roadmap</h2>
            <p className="mt-1 text-sm text-stone-600">Preparation steps from the current evidence. Completing a step does not change competency strength.</p>
          </div>
          {data.lifecycle && (
            <details className="text-sm text-stone-600">
              <summary className="font-semibold text-stone-700">How the roadmap updates</summary>
              <p className="mt-1 max-w-xl">{data.lifecycle}</p>
            </details>
          )}
        </div>
        {!data.actions.length && <p className="mt-3 text-stone-600">Complete an interview to collect new evidence.</p>}
        <ol className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          {roadmap.map((action, index) => (
            <li key={action.domain + action.name + index} className="relative min-w-0">
              <div className="mb-2 flex items-center gap-2">
                <span
                  className={`grid h-8 w-8 shrink-0 place-items-center rounded-full text-sm font-semibold ${
                    index === 0 ? "bg-[#FACC15] text-stone-900" : "bg-[#F0FDF4] text-[#166534]"
                  }`}
                >
                  {index + 1}
                </span>
                {index < roadmap.length - 1 && <span className="hidden h-0.5 flex-1 bg-[#E5E7EB] xl:block" aria-hidden="true" />}
              </div>
              <details className={`rounded-xl border px-3 py-3 ${index === 0 ? "border-[#FACC15] bg-[#FEF9C3]/50" : "border-[#E5E7EB] bg-white"}`}>
                <summary className="flex cursor-pointer items-start gap-2">
                  <Icon yellow={index === 0}>
                    <Glyph path="M5 12h14M13 6l6 6-6 6" />
                  </Icon>
                  <span className="min-w-0 break-words font-semibold">{action.objective || action.name}</span>
                </summary>
                <p className="mt-2 text-sm text-stone-600">{action.reason}</p>
                <p className="mt-2">{action.step}</p>
                {action.effect && <p className="mt-1 text-sm text-stone-600">{action.effect}</p>}
                <ActionButton action={action} launch={launch} />
              </details>
            </li>
          ))}
        </ol>
        {data.actions.length > 4 && (
          <button type="button" className={link + " mt-3"} onClick={() => setAllSteps(!allSteps)}>
            {allSteps ? "Show fewer steps" : "View all steps (" + data.actions.length + ")"}
          </button>
        )}
      </section>

      <div className="grid grid-cols-1 items-start gap-4 lg:grid-cols-2">
        <section className={card}>
          <h2 className="text-lg font-semibold">Role alignment</h2>
          <p className="mt-1 text-sm text-stone-600">Your evidence against the target requirements.</p>
          <div className="mt-3">
            <TargetEditor key={JSON.stringify([data.role, data.requirements, data.preferred ?? []])} data={data} />
          </div>
          <div className="mt-4 flex flex-wrap items-center gap-4 border-t border-stone-200 pt-4">
            <ProgressRing value={data.coverage} label="Role coverage" />
            <div className="min-w-0 flex-1 basis-40">
              <p className="text-stone-600">
                {data.requirements.length
                  ? `${data.covered} of ${data.requirements.length} requirements have sufficient evidence.`
                  : "Add role requirements to measure alignment."}
              </p>
              <button type="button" className={link + " mt-2"} onClick={() => show("role")}>
                Review role evidence
              </button>
            </div>
          </div>
          {!!data.requirement_statuses?.length && (
            <div className="mt-3 flex flex-wrap gap-1.5">
              {data.requirement_statuses.map(({ name, state }) => (
                <span key={name} className={`rounded-md px-2 py-1 text-sm font-medium ${tone(state)}`}>
                  {name}
                </span>
              ))}
            </div>
          )}
          {data.alignment && (
            <div className="mt-4 grid gap-2 sm:grid-cols-2">
              {(
                [
                  ["Demonstrated", data.alignment.demonstrated],
                  ["Developing", data.alignment.developing],
                  ["Gaps with evidence", data.alignment.gaps],
                  ["Unassessed", data.alignment.unassessed],
                  ["Insufficient evidence", data.alignment.insufficient],
                ] as const
              ).map(([label, names]) => (
                <div key={label} className={`rounded-xl px-3 py-2 ${tone(label)}`}>
                  <p className="flex items-baseline justify-between gap-2 text-sm font-semibold">
                    <span>{label}</span>
                    <span className="tabular-nums">{names.length}</span>
                  </p>
                  {names.length > 4 ? (
                    <details className="mt-1">
                      <summary className="cursor-pointer text-sm">{names.length} requirements</summary>
                      <p className="mt-1 text-sm">{names.join(", ")}</p>
                    </details>
                  ) : (
                    <p className="mt-1 text-sm">{names.length ? names.join(", ") : "None"}</p>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>

        <section ref={plan} id="action-plan" className={card + " scroll-mt-24"}>
          <h2 className="flex items-center gap-2 text-lg font-semibold">
            <span className="h-4 w-1.5 rounded bg-[#FACC15]" />
            Action plan preview
          </h2>
          {!data.actions.length && <p className="mt-3">Complete an interview to collect new evidence.</p>}
          {actionRows.map((action, index) => (
            <details
              key={action.domain + action.name + index}
              className={`mt-3 rounded-xl border px-3 py-2 ${index === 0 ? "border-[#FACC15] bg-[#FEF9C3]/50" : "border-stone-200"}`}
            >
              <summary className="cursor-pointer">
                <span className="font-semibold">
                  {index + 1}. {action.objective || action.name}
                </span>
              </summary>
              <p className="mt-2 text-sm text-stone-600">{action.reason}</p>
              <p className="mt-2">{action.step}</p>
              {action.evidence && <p className="mt-1 text-sm">Supporting evidence · {action.evidence}</p>}
              {action.completion && <p className="text-sm">Completion · {action.completion}</p>}
              {action.effect && <p className="mt-1 text-sm text-stone-600">{action.effect}</p>}
              <ActionButton action={action} launch={launch} />
            </details>
          ))}
          {data.actions.length > 4 && (
            <button type="button" className={link + " mt-3"} onClick={() => setAll(!all)}>
              {all ? "Show fewer" : "View full action plan (" + data.actions.length + ")"}
            </button>
          )}
          {!career?.assessment && !!career?.recommendations?.length && (
            <ul className="mt-3 space-y-2" data-testid="career-recommendations">
              {career.recommendations.slice(0, 5).map((row) => (
                <li key={row.topic} className="rounded-xl border border-stone-200 px-3 py-2">
                  <p className="font-semibold">{row.topic}</p>
                  <p className="text-sm text-stone-600">{row.why}</p>
                  {evidenceBasis(row.evidence_basis) && (
                    <p className="text-sm text-stone-500">Evidence basis: {evidenceBasis(row.evidence_basis)}</p>
                  )}
                </li>
              ))}
            </ul>
          )}
          <div className="mt-4 flex flex-wrap gap-3">
            <Link className={link} to="/prepare#practice">
              Targeted Practice
            </Link>
            <Link className={link} to="/prepare#profile">
              Profile Validation
            </Link>
            <Link className={link} to="/prepare">
              Roadmap
            </Link>
          </div>
        </section>
      </div>

      <section className={card} data-testid="project-prep-panel">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0">
            <h2 className="text-lg font-semibold">Project and internship preparation</h2>
            <p className="mt-1 text-sm text-stone-600">Claims describe experience. Practical evidence comes from assessed answers.</p>
          </div>
          <Link className={link} to="/onboarding">Edit Vault</Link>
        </div>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
          {projectCards.map((item, index) => (
            <details key={item.title + index} className="min-w-0 rounded-2xl border border-[#E5E7EB] bg-stone-50 px-3 py-3">
              <summary className="flex cursor-pointer items-start gap-3">
                <Icon yellow={Boolean(item.gaps?.length || item.clarify?.length)}>
                  <Glyph path={item.kind === "project" ? "M4 7h16v12H4zM8 7V5h8v2" : "M8 7a4 4 0 1 1 8 0v2H8zM5 21v-2a7 7 0 0 1 14 0v2"} />
                </Icon>
                <span className="min-w-0 flex-1">
                  <span className="block break-words font-semibold">{item.title}</span>
                  <span className="mt-1 block text-sm text-stone-600">
                    {item.status || "Claim"}
                    {item.tech ? ` · ${item.tech}` : ""}
                  </span>
                  {!!(item.gaps?.length || item.clarify?.length) && (
                    <span className="mt-2 inline-flex rounded-full bg-[#FEF9C3] px-2 py-1 text-sm text-[#111827]">Needs clarification</span>
                  )}
                </span>
              </summary>
              <div className="mt-2 space-y-1 text-[15px] text-stone-700">
                {item.scope && <p>Scope · {item.scope}</p>}
                {item.contribution && <p>Contribution · {item.contribution}</p>}
                {item.outcome && <p>Outcome · {item.outcome}</p>}
                {item.details &&
                  Object.entries(item.details).map(([key, value]) => (
                    <p key={key}>
                      {key} · {value}
                    </p>
                  ))}
                {!!item.gaps?.length && <p className="rounded-lg bg-[#FEF9C3] px-2 py-1">Clarify {item.gaps.join(", ")}</p>}
                {!!item.clarify?.length && <p>{item.clarify.join(" · ")}</p>}
              </div>
            </details>
          ))}
        </div>
        {projectRows.length > 4 && (
          <button type="button" className={link + " mt-3"} onClick={() => setAllProjects(!allProjects)}>
            {allProjects ? "Show fewer" : "View all (" + projectRows.length + ")"}
          </button>
        )}
        {!projectRows.length && <p className="mt-3 text-stone-600">No project or internship documentation is available yet.</p>}
        {projects?.projects?.length && track ? (
          <button type="button" className={button + " mt-3"} onClick={() => defend(track)}>
            Start Project Defence
          </button>
        ) : (
          <Link className={link + " mt-3 inline-block"} to="/prepare#profile">
            Check profile details
          </Link>
        )}
      </section>

      <div className="grid grid-cols-1 items-start gap-4 lg:grid-cols-2">
        <section className={card}>
          <h2 className="text-lg font-semibold">Practical and professional</h2>
          <p className="mt-1 text-sm text-stone-600">Workplace skills from interview evidence.</p>
          <div className="mt-3 space-y-2">
            {workplaceRows.map((item) => (
              <details key={item.domain + item.name} className="rounded-xl border border-stone-200 px-3 py-2">
                <summary className="flex cursor-pointer items-center justify-between gap-2">
                  <span>
                    <span className="font-semibold">{item.name}</span>
                    <span className="mt-0.5 block text-sm text-stone-600">
                      {sections[item.domain]} · {item.evidence.length} scored answers
                    </span>
                  </span>
                  <span className={`rounded-full px-2 py-1 text-sm ${tone(item.state)}`}>{item.state}</span>
                </summary>
                <p className="mt-2 text-stone-600">{item.reason}</p>
                <button
                  type="button"
                  className={link + " mt-2"}
                  onClick={() => {
                    setFilter("");
                    setDomain(item.domain);
                    assess.current?.scrollIntoView({ block: "start" });
                  }}
                >
                  Open {sections[item.domain].toLowerCase()} evidence
                </button>
              </details>
            ))}
            {workplaceOpen.length > 4 && (
              <button type="button" className={link} onClick={() => setAllWorkplace(!allWorkplace)}>
                {allWorkplace ? "Show fewer" : "View all (" + workplaceOpen.length + ")"}
              </button>
            )}
            {!!workplaceLater.length && (
              <details className="rounded-xl border border-stone-200 px-3 py-2">
                <summary className="cursor-pointer font-semibold text-stone-700">
                  Not assessed ({workplaceLater.length})
                </summary>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {workplaceLater.map((item) => (
                    <button
                      key={item.domain + item.name}
                      type="button"
                      className="rounded-md bg-stone-100 px-2 py-1 text-sm text-stone-700"
                      onClick={() => {
                        setFilter("");
                        setDomain(item.domain);
                        assess.current?.scrollIntoView({ block: "start" });
                      }}
                    >
                      {item.name}
                    </button>
                  ))}
                </div>
              </details>
            )}
            {!workplace.length && (
              <p className="text-stone-600">No practical or professional competencies are listed yet.</p>
            )}
          </div>
        </section>

        <section className={card}>
          <h2 className="text-lg font-semibold">Reassessment history</h2>
          {!data.history.length && (
            <p className="mt-2 text-stone-600">Repeat an assessed skill with a different question to compare results.</p>
          )}
          {historyRows.map((row) => (
            <details key={row.turn_id} className="mt-2 rounded-xl border border-stone-200 px-3 py-2">
              <summary className="cursor-pointer">
                {row.name} · {formatDate(row.date)}
              </summary>
              <p className="mt-2 flex flex-wrap items-center gap-2">
                <span className={`rounded-full px-2 py-1 text-sm ${tone(row.before)}`}>{row.before}</span>
                <span aria-hidden="true">→</span>
                <span className={`rounded-full px-2 py-1 text-sm ${tone(row.after)}`}>{row.after}</span>
              </p>
              <p className="mt-2">{row.explanation}</p>
              <p className="text-sm text-stone-500">
                Questions {row.previous} → {row.turn_id}
              </p>
            </details>
          ))}
          {data.history.length > 4 && (
            <button type="button" className={link + " mt-3"} onClick={() => setAllHistory(!allHistory)}>
              {allHistory ? "Show fewer" : "View all (" + data.history.length + ")"}
            </button>
          )}
        </section>
      </div>

      {focus && track && (
        <StartInterviewModal
          track={{ id: track.id, subject: track.subject }}
          onClose={() => setFocus(null)}
          assessment={focus}
        />
      )}
    </div>
  );
}
