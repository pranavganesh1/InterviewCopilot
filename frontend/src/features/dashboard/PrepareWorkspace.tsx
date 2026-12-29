import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import type { ProfileReviewItem, ProjectIntelligence } from "../../lib/api";
import { useDashboard } from "./DashboardContext";

type TabId = "roadmap" | "practice" | "defence" | "profile";
type StatusFilter = "all" | ProfileReviewItem["status"];

type PrepProject = NonNullable<NonNullable<ProjectIntelligence["projects"]>>[number] & {
  purpose?: string | null;
};

const TABS: { id: TabId; label: string }[] = [
  { id: "roadmap", label: "Roadmap" },
  { id: "practice", label: "Targeted Practice" },
  { id: "defence", label: "Project Defence" },
  { id: "profile", label: "Profile Validation" },
];

const GROUP_LABEL: Record<string, string> = {
  skill: "Skills",
  skills: "Skills",
  project: "Projects",
  projects: "Projects",
  education: "Education",
  internship: "Experience",
  internships: "Experience",
  experience: "Experience",
  work: "Experience",
  achievement: "Achievements",
  achievements: "Achievements",
  award: "Achievements",
};

const GROUP_ORDER = ["Skills", "Projects", "Education", "Experience", "Achievements"];

const FLOW = [
  {
    id: "interview",
    label: "Interview",
    href: "/tracks",
    hint: "Start or resume an interview.",
  },
  {
    id: "assessment",
    label: "Assessment",
    href: "/progress",
    hint: "Scores from completed interviews.",
  },
  {
    id: "evidence",
    label: "Evidence",
    href: "/readiness",
    hint: "What those interviews actually showed.",
  },
  {
    id: "intelligence",
    label: "Career Intelligence",
    href: "/readiness",
    hint: "How prepared you are for the target role.",
  },
  {
    id: "practice",
    label: "Practice",
    hint: "Practise the next gap on this page.",
  },
  {
    id: "reassess",
    label: "Reassessment",
    href: "/readiness#assess",
    hint: "Choose a skill for a fresh independent question."
  },
] as const;

function statusLabel(status: string) {
  if (status === "confirmed") return "Confirmed";
  if (status === "needs_clarification") return "Needs clarification";
  if (status === "not_assessed") return "Not assessed";
  return status;
}

function completionLabel(completion: string | undefined) {
  if (completion === "completed") return "Completed";
  if (completion === "in_progress") return "In progress";
  if (completion === "not_started") return "Not started";
  return null;
}

function techTags(value: string[] | string | null | undefined): string[] {
  if (Array.isArray(value)) return value.filter(Boolean);
  if (typeof value === "string" && value.trim()) {
    return value.split(",").map((part) => part.trim()).filter(Boolean);
  }
  return [];
}

function iconIndex(name: string) {
  let n = 0;
  for (const ch of name) n = (n + ch.charCodeAt(0)) % 4;
  return n;
}

export default function PrepareWorkspace() {
  const { user } = useAuth();
  const { a, d } = useDashboard();
  const [tab, setTab] = useState<TabId>(() => TABS.find(item => "#" + item.id === window.location.hash)?.id ?? "roadmap");
  const [filter, setFilter] = useState<StatusFilter>("all");
  const [query, setQuery] = useState("");
  const [selectedStep, setSelectedStep] = useState<string | null>(null);
  const [selectedProject, setSelectedProject] = useState<number | null>(null);
  const [selectedInternship, setSelectedInternship] = useState<number | null>(null);
  const [editingSummary, setEditingSummary] = useState(false);
  const [draft, setDraft] = useState(d.review?.summary ?? "");
  const [syncedSummary, setSyncedSummary] = useState(d.review?.summary ?? "");
  const dialogRef = useRef<HTMLDialogElement>(null);

  const incomingSummary = d.review?.summary ?? "";
  if (!editingSummary && incomingSummary !== syncedSummary) {
    setSyncedSummary(incomingSummary);
    setDraft(incomingSummary);
  }

  const review = d.review;
  const sourceItems = review?.item_statuses;
  const items = sourceItems ?? [];
  const confirmedCount =
    review?.confirmed?.length ?? items.filter((item) => item.status === "confirmed").length;
  const clarifyCount =
    review?.needs_clarification?.length ??
    items.filter((item) => item.status === "needs_clarification").length;
  const unassessedCount =
    review?.not_assessed?.length ??
    items.filter((item) => item.status === "not_assessed").length;
  const targetRole =
    d.targetRole ||
    review?.goal_labels?.find((label) => /role|engineer|intern|analyst|developer/i.test(label)) ||
    review?.goal_labels?.[0] ||
    null;
  const next = d.primaryNext;
  const reviewNext = review?.next_action;
  const projects = (d.career.data?.project_intelligence?.projects ?? []) as PrepProject[];
  const internships = d.career.data?.project_intelligence?.internships ?? [];
  const defense = d.career.data?.project_defense;
  const focus = d.trackList.find((track) => track.id === d.focusTrackId);

  const visibleItems = useMemo(() => {
    const list = sourceItems ?? [];
    const q = query.trim().toLowerCase();
    return list.filter((item) => {
      if (filter !== "all" && item.status !== filter) return false;
      if (!q) return true;
      return `${item.title} ${item.reason} ${item.category}`.toLowerCase().includes(q);
    });
  }, [sourceItems, filter, query]);

  const grouped = useMemo(() => {
    const buckets = new Map<string, ProfileReviewItem[]>();
    for (const item of visibleItems) {
      const key = (item.category || "other").toLowerCase();
      const label = GROUP_LABEL[key] || item.category || "Other";
      const list = buckets.get(label) ?? [];
      list.push(item);
      buckets.set(label, list);
    }
    const known = GROUP_ORDER.filter((label) => buckets.has(label));
    const rest = [...buckets.keys()].filter((label) => !GROUP_ORDER.includes(label)).sort();
    return [...known, ...rest].map((label) => ({ label, items: buckets.get(label)! }));
  }, [visibleItems]);

  const drawerOpen = selectedProject != null || selectedInternship != null;
  useEffect(() => {
    const el = dialogRef.current;
    if (!el) return;
    if (drawerOpen && !el.open) el.showModal();
    if (!drawerOpen && el.open) el.close();
  }, [drawerOpen]);

  function openFilter(nextFilter: StatusFilter) {
    setFilter(nextFilter);
    setTab("profile");
  }

  function closeDrawer() {
    setSelectedProject(null);
    setSelectedInternship(null);
  }

  function practiseConcept(subject: string) {
    a.startRecommended.mutate({ subject, track_type: "topic" });
  }

  const activeProject = selectedProject != null ? projects[selectedProject] : null;
  const activeInternship = selectedInternship != null ? internships[selectedInternship] : null;

  return (
    <div className="min-w-0 space-y-3" data-testid="preparation-review">
      <header className="grid items-center gap-3 lg:grid-cols-[minmax(0,1fr)_340px] lg:gap-6">
        <div className="min-w-0">
          <h1 className="text-2xl font-semibold tracking-tight text-ink">Prepare</h1>
          <p className="mt-1 text-sm text-ink-soft">
            Roadmap, targeted practice, and project defence.{" "}
            <Link to="/readiness#assess" className="font-semibold text-[#166534] underline">Reassess a competency</Link>
          </p>
          {review && (
            <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
              <span className="text-ink-faint">Profile signals</span>
              <SignalChip
                tone="green"
                count={confirmedCount}
                label="Confirmed"
                onClick={() => openFilter("confirmed")}
              />
              <SignalChip
                tone="yellow"
                count={clarifyCount}
                label="Need clarification"
                onClick={() => openFilter("needs_clarification")}
              />
              <SignalChip
                tone="neutral"
                count={unassessedCount}
                label="Not assessed"
                onClick={() => openFilter("not_assessed")}
              />
            </div>
          )}
          {a.refreshReviewError && (
            <p
              role="alert"
              data-testid="preparation-review-refresh-error"
              className="mt-2 text-xs text-red-800"
            >
              {a.refreshReviewError}
            </p>
          )}
        </div>
        <PrepareIllustration />
      </header>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <div role="tablist" aria-label="Preparation" className="flex flex-wrap gap-1.5">
          {TABS.map((item) => {
            const selected = tab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                role="tab"
                id={`prepare-tab-${item.id}`}
                aria-selected={selected}
                aria-controls={`prepare-panel-${item.id}`}
                onClick={() => setTab(item.id)}
                className={`rounded-full border px-3 py-1.5 text-xs font-semibold ${
                  selected
                    ? "border-accent/30 bg-mint text-accent-ink"
                    : "border-line bg-surface text-ink hover:bg-page"
                }`}
              >
                {item.label}
              </button>
            );
          })}
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="text-ink-faint">
            Target role:{" "}
            <span className="font-semibold text-ink">
              {targetRole || "Set in Onboarding"}
            </span>
          </span>
          <Link to="/onboarding" className="font-semibold text-accent-ink hover:underline">
            Update Goal
          </Link>
          {user?.onboarding_completed && (
            <button
              type="button"
              data-testid="preparation-review-refresh"
              disabled={a.reviewBusy}
              onClick={() => {
                if (a.refreshReview.isPending) return;
                a.refreshReview.mutate();
              }}
              className="font-semibold text-accent-ink hover:underline disabled:opacity-50"
            >
              {a.refreshReview.isPending ? "Refreshing…" : "Refresh plan"}
            </button>
          )}
        </div>
      </div>

      {next && (
        <section
          className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-highlight/80 bg-accent-soft px-3 py-2.5"
          data-testid="next-action"
          data-kind={next.kind || "recommend_track"}
        >
          <div className="min-w-0" data-testid="career-preparation-loop">
            <div className="flex items-start gap-2">
              <BoltIcon />
              <div className="min-w-0">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-accent-ink">
                  Next action
                </p>
                <p className="text-sm font-semibold text-ink">{next.title}</p>
                {next.reason && (
                  <details className="mt-0.5">
                    <summary className="cursor-pointer text-[11px] font-medium text-ink-soft">
                      Details
                    </summary>
                    <p className="mt-1 text-xs text-ink-soft">{next.reason}</p>
                  </details>
                )}
              </div>
            </div>
          </div>
          {reviewNext ? (
            <button
              type="button"
              disabled={a.reviewBusy}
              onClick={() => a.handleNextAction(reviewNext)}
              className="rounded-full bg-accent px-3 py-1.5 text-xs font-semibold text-white hover:bg-accent-strong disabled:opacity-50"
            >
              {next.action_label || "Continue"}
            </button>
          ) : next.href ? (
            <Link
              to={next.href}
              className="rounded-full bg-accent px-3 py-1.5 text-xs font-semibold text-white hover:bg-accent-strong"
            >
              {next.action_label || "Continue"}
            </Link>
          ) : null}
        </section>
      )}

      <div
        role="tabpanel"
        id="prepare-panel-roadmap"
        aria-labelledby="prepare-tab-roadmap"
        hidden={tab !== "roadmap"}
        className="prepare-panel"
      >
        {Boolean(d.career.data?.assessment?.actions.length) && (
          <section className="mb-5 rounded-xl border border-green-200 bg-white p-4">
            <h2 className="font-semibold text-[#166534]">Assessment priorities</h2>
            <p className="mt-1 text-xs text-stone-600">
              {d.career.data?.assessment?.lifecycle ||
                "Preparation updates the roadmap. Competency strength changes only after new assessed answers."}
            </p>
            <ol className="mt-2 space-y-2 border-l-2 border-yellow-400 pl-4">
              {d.career.data?.assessment?.actions.slice(0, 3).map(action => (
                <li key={action.domain + action.name}>
                  <details>
                    <summary className="cursor-pointer py-1 font-medium">{action.name}</summary>
                    {action.objective && <p className="text-sm">{action.objective}</p>}
                    <p>{action.step}</p>
                    <p className="text-sm">{action.reason}</p>
                    {action.completion && <p className="text-sm">Practice criteria: {action.completion}</p>}
                    {action.effect && <p className="text-sm">{action.effect}</p>}
                    {action.domain === "profile" ? <button className="text-green-800 underline" onClick={() => setTab("profile")}>Review profile</button> : action.domain === "project" ? <button className="text-green-800 underline" onClick={() => setTab("defence")}>Prepare project defence</button> : <Link className="text-green-800 underline" to="/readiness#assess">Review evidence and practice</Link>}
                  </details>
                </li>
              ))}
            </ol>
          </section>
        )}
        <RoadmapPanel
          steps={d.roadmapSteps}
          busy={a.reviewBusy}
          selectedStep={selectedStep}
          onSelect={setSelectedStep}
          onStart={(step) =>
            a.startRecommended.mutate({
              subject: step.subject,
              track_type: step.track_type || "topic",
            })
          }
        />
      </div>

      <div
        role="tabpanel"
        id="prepare-panel-practice"
        aria-labelledby="prepare-tab-practice"
        hidden={tab !== "practice"}
        className="prepare-panel"
      >
        <PracticePanel
          gaps={d.improveItems}
          strengths={d.strengthItems}
          topics={d.dash?.recommended_topics ?? []}
          canPractise={Boolean(focus)}
          busy={a.reviewBusy}
          onPractiseWeak={() => {
            if (!focus) return;
            a.setStartFocusWeak(true);
            a.setStartDefenseMode(false);
            a.setStartTrack(focus);
          }}
          onPractiseConcept={practiseConcept}
        />
      </div>

      <div
        role="tabpanel"
        id="prepare-panel-defence"
        aria-labelledby="prepare-tab-defence"
        hidden={tab !== "defence"}
        className="prepare-panel"
      >
        <section data-testid="project-prep-panel" aria-labelledby="project-prep-heading">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h2 id="project-prep-heading" className="text-sm font-semibold text-ink">
              Projects and internships
            </h2>
            <Link to="/onboarding" className="text-xs font-semibold text-accent-ink hover:underline">
              Edit vault
            </Link>
          </div>
          {projects.length === 0 && internships.length === 0 ? (
            <p
              className="rounded-lg border border-dashed border-line px-3 py-6 text-center text-sm text-ink-faint"
              data-testid="project-prep-empty"
            >
              Add projects or internships in your profile vault to prepare defence questions.
            </p>
          ) : (
            <div className="space-y-3">
              {projects.length > 0 && (
                <ul className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
                  {projects.map((project, index) => (
                    <li key={`${project.name || "project"}-${index}`}>
                      <ProjectTile
                        name={project.name || "Untitled project"}
                        status={
                          project.discussion_ready ? "Ready to discuss" : "Needs clarification"
                        }
                        tags={techTags(project.technologies).slice(0, 3)}
                        onOpen={() => {
                          setSelectedInternship(null);
                          setSelectedProject(index);
                        }}
                      />
                    </li>
                  ))}
                </ul>
              )}
              {internships.length > 0 && (
                <ul className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
                  {internships.map((item, index) => (
                    <li key={`${item.title || "internship"}-${index}`}>
                      <ProjectTile
                        name={item.title || "Internship"}
                        status="Internship claim"
                        tags={["Internship"]}
                        testId="internship-prep-item"
                        onOpen={() => {
                          setSelectedProject(null);
                          setSelectedInternship(index);
                        }}
                      />
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
          {defense?.has_data && (
            <details className="mt-2" data-testid="project-defense-signals">
              <summary className="cursor-pointer text-xs font-medium text-ink-soft">
                Interview defence signals
              </summary>
              <p className="mt-1 text-xs text-ink">
                Assessed: {(defense.projects_assessed ?? []).slice(0, 4).join(", ") || "—"}
              </p>
              {(defense.knowledge_gaps?.length ?? 0) > 0 && (
                <p className="mt-1 text-xs text-ink-soft">
                  Gaps: {defense.knowledge_gaps!.slice(0, 3).join("; ")}
                </p>
              )}
            </details>
          )}
          {d.career.data?.project_intelligence?.note && (
            <p className="mt-2 text-[11px] text-ink-faint">
              {d.career.data.project_intelligence.note}
            </p>
          )}
        </section>
      </div>

      <div
        role="tabpanel"
        id="prepare-panel-profile"
        aria-labelledby="prepare-tab-profile"
        hidden={tab !== "profile"}
        className="prepare-panel"
      >
        <ProfilePanel
          reviewReady={Boolean(review)}
          onboardingDone={Boolean(user?.onboarding_completed)}
          query={query}
          filter={filter}
          groups={grouped}
          pending={a.reviewBusy}
          summary={review?.summary}
          editing={editingSummary}
          draft={draft}
          onQuery={setQuery}
          onFilter={setFilter}
          onEdit={() => setEditingSummary(true)}
          onCancel={() => {
            setEditingSummary(false);
            setDraft(review?.summary ?? "");
          }}
          onDraft={setDraft}
          onSave={() => {
            const nextSummary = draft.trim();
            if (!nextSummary) return;
            a.saveReview.mutate({ summary: nextSummary });
            setEditingSummary(false);
          }}
          onConfirm={(itemId) =>
            a.saveReview.mutate({
              item_statuses: [
                {
                  item_id: itemId,
                  status: "confirmed",
                  reason: "Confirmed by you from the dashboard.",
                },
              ],
            })
          }
        />
      </div>

      <PreparationFlow onPractice={() => setTab("practice")} />

      <dialog
        ref={dialogRef}
        className="prepare-drawer"
        aria-labelledby="prepare-drawer-title"
        onClose={closeDrawer}
      >
        <div className="max-h-[inherit] overflow-y-auto p-4">
          <div className="flex items-start justify-between gap-3">
            <h2 id="prepare-drawer-title" className="text-base font-semibold text-ink">
              {activeProject?.name || activeInternship?.title || "Preparation detail"}
            </h2>
            <button
              type="button"
              onClick={closeDrawer}
              className="text-xs font-semibold text-ink-soft hover:text-ink"
            >
              Close
            </button>
          </div>
          {activeProject && (
            <ProjectDetail
              project={activeProject}
              canDefend={Boolean(focus)}
              onDefend={() => {
                if (!focus) return;
                closeDrawer();
                a.setStartFocusWeak(false);
                a.setStartDefenseMode(true);
                a.setStartTrack(focus);
              }}
            />
          )}
          {activeInternship && <InternshipDetail item={activeInternship} />}
        </div>
      </dialog>
    </div>
  );
}

function SignalChip({
  tone,
  count,
  label,
  onClick,
}: {
  tone: "green" | "yellow" | "neutral";
  count: number;
  label: string;
  onClick: () => void;
}) {
  const toneClass =
    tone === "green"
      ? "bg-mint text-accent-ink"
      : tone === "yellow"
        ? "bg-highlight/50 text-ink"
        : "bg-page text-ink-soft ring-1 ring-line";
  return (
    <button
      type="button"
      onClick={onClick}
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 font-medium ${toneClass}`}
    >
      <span className="font-semibold">{count}</span>
      {label}
    </button>
  );
}

function PrepareIllustration() {
  return (
    <svg
      viewBox="0 0 280 112"
      className="prepare-illustration mx-auto h-40 w-full max-w-[340px] lg:mx-0 lg:h-[168px] lg:w-[340px]"
      data-testid="prepare-illustration"
      aria-hidden="true"
    >
      <ellipse cx="78" cy="96" rx="62" ry="10" className="fill-mint" />
      <ellipse cx="210" cy="98" rx="62" ry="11" className="fill-mint" />
      <path
        d="M24 80 C 62 74, 86 60, 118 64 S 168 82, 236 46"
        fill="none"
        className="prepare-draw stroke-accent"
        pathLength="140"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
      <circle cx="86" cy="66" r="8" className="fill-surface stroke-accent" strokeWidth="1.6" />
      <path d="M82.5 66.2 85.2 69 90 63.5" fill="none" className="prepare-check stroke-accent" strokeWidth="1.7" strokeLinecap="round" />
      <circle cx="124" cy="74" r="8" className="fill-surface stroke-accent" strokeWidth="1.6" />
      <path d="M120.5 74.2 123.2 77 128 71.5" fill="none" className="prepare-check stroke-accent" strokeWidth="1.7" strokeLinecap="round" />
      <path d="M166 34c2-10 8-14 12-12 5 2 6 10 4 16" className="fill-accent" />
      <circle cx="176" cy="28" r="7" className="fill-highlight stroke-ink" strokeWidth="1" />
      <path d="M162 58c1-10 7-16 14-16s13 6 14 16v6h-28z" className="fill-accent" />
      <rect x="158" y="64" width="34" height="16" rx="2" className="fill-ink" />
      <rect x="161" y="67" width="28" height="9" rx="1" className="fill-mint" />
      <path d="M166 71h18" className="stroke-accent" strokeWidth="1.2" />
      <path d="M196 58 L228 48" fill="none" className="stroke-accent" strokeWidth="1.4" strokeLinecap="round" />
      <circle
        r="4.5"
        cx="0"
        cy="0"
        className="prepare-traveler fill-highlight stroke-accent"
        strokeWidth="1.2"
      />
      <circle cx="248" cy="42" r="12" className="fill-highlight" />
      <circle cx="248" cy="42" r="7" fill="none" className="stroke-ink" strokeWidth="1.3" />
      <circle cx="248" cy="42" r="2" className="fill-ink" />
    </svg>
  );
}

function BoltIcon() {
  return (
    <svg viewBox="0 0 24 24" className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden="true">
      <path fill="currentColor" d="M13 2 4 14h7l-1 8 9-12h-7l1-8z" />
    </svg>
  );
}

function TopicIcon({ name }: { name: string }) {
  const index = iconIndex(name);
  const common = { viewBox: "0 0 24 24", className: "h-4 w-4", "aria-hidden": true as const };
  if (index === 0) {
    return (
      <svg {...common}>
        <ellipse cx="12" cy="6" rx="7" ry="3" fill="none" stroke="currentColor" strokeWidth="1.6" />
        <path d="M5 6v6c0 1.7 3.1 3 7 3s7-1.3 7-3V6" fill="none" stroke="currentColor" strokeWidth="1.6" />
        <path d="M5 12v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6" fill="none" stroke="currentColor" strokeWidth="1.6" />
      </svg>
    );
  }
  if (index === 1) {
    return (
      <svg {...common}>
        <circle cx="11" cy="11" r="6" fill="none" stroke="currentColor" strokeWidth="1.6" />
        <path d="M16 16l4 4" stroke="currentColor" strokeWidth="1.6" />
      </svg>
    );
  }
  if (index === 2) {
    return (
      <svg {...common}>
        <path d="M12 3 5 6v6c0 4 3 6.5 7 8 4-1.5 7-4 7-8V6l-7-3z" fill="none" stroke="currentColor" strokeWidth="1.6" />
      </svg>
    );
  }
  return (
    <svg {...common}>
      <rect x="4" y="4" width="16" height="16" rx="3" fill="none" stroke="currentColor" strokeWidth="1.6" />
      <path d="M8 12h8M12 8v8" stroke="currentColor" strokeWidth="1.6" />
    </svg>
  );
}

function RoadmapPanel({
  steps,
  busy,
  selectedStep,
  onSelect,
  onStart,
}: {
  steps: ReturnType<typeof useDashboard>["d"]["roadmapSteps"];
  busy: boolean;
  selectedStep: string | null;
  onSelect: (id: string | null) => void;
  onStart: (step: ReturnType<typeof useDashboard>["d"]["roadmapSteps"][number]) => void;
}) {
  return (
    <section>
      <div className="mb-2 flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold text-ink">Preparation roadmap</h2>
        <Link to="/readiness" className="text-xs font-semibold text-accent-ink hover:underline">
          View full roadmap
        </Link>
      </div>
      {steps.length === 0 ? (
        <p className="text-sm text-ink-faint">
          Finish onboarding or an interview to unlock a roadmap.
        </p>
      ) : (
        <div className="relative">
          <div className="prepare-march-line absolute bottom-3 left-[11px] top-3" />
          <ol className="space-y-2" data-testid="dashboard-roadmap">
            {steps.map((step, index) => {
              const priority = step.priority || (index === 0 ? "high" : "medium");
              const high = /high/i.test(priority);
              const completion = completionLabel(step.completion);
              const done = step.completion === "completed";
              const title = String(step.title || "Step").replace(/^revisit:\s*/i, "");
              const evidence = step.evidence || step.practise;
              const open = selectedStep === step.id;
              return (
                <li key={step.id} className="relative pl-8">
                  <span
                    className={`absolute left-0 top-2 grid h-6 w-6 place-items-center rounded-full border ${
                      done
                        ? "border-accent bg-mint text-accent"
                        : "border-highlight bg-accent-soft text-ink"
                    }`}
                  >
                    {done ? (
                      <svg viewBox="0 0 16 16" className="h-3.5 w-3.5" aria-hidden="true">
                        <path
                          d="M3 8.5 6.2 12 13 4"
                          fill="none"
                          className="prepare-check stroke-accent"
                          strokeWidth="1.8"
                        />
                      </svg>
                    ) : (
                      <span className="h-2 w-2 rounded-full bg-highlight" />
                    )}
                  </span>
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      aria-expanded={open}
                      onClick={() => onSelect(open ? null : step.id)}
                      className="text-left text-sm font-semibold text-ink hover:underline"
                    >
                      {title}
                    </button>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                        high ? "bg-rose-50 text-rose-700" : "bg-highlight/60 text-ink"
                      }`}
                    >
                      {high ? "High priority" : "Medium"}
                    </span>
                    {completion && (
                      <span className="text-[11px] font-medium text-ink-soft">{completion}</span>
                    )}
                    {step.subject && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => onStart(step)}
                        className="text-xs font-semibold text-accent-ink hover:underline disabled:opacity-50"
                      >
                        {done ? "Practise again" : step.action_label || "Practice"}
                      </button>
                    )}
                  </div>
                  {evidence && (
                    <details
                      className="mt-0.5"
                      open={open}
                      onToggle={(event) => {
                        const isOpen = event.currentTarget.open;
                        onSelect(isOpen ? step.id : null);
                      }}
                    >
                      <summary className="cursor-pointer text-[11px] font-medium text-ink-faint">
                        Evidence
                      </summary>
                      <p className="mt-1 max-w-xl text-[11px] text-ink-faint">{evidence}</p>
                      {step.why && step.why !== evidence && (
                        <p className="mt-1 max-w-xl text-[11px] text-ink-soft">{step.why}</p>
                      )}
                    </details>
                  )}
                </li>
              );
            })}
          </ol>
        </div>
      )}
    </section>
  );
}

function PracticePanel({
  gaps,
  strengths,
  topics,
  canPractise,
  busy,
  onPractiseWeak,
  onPractiseConcept,
}: {
  gaps: string[];
  strengths: string[];
  topics: string[];
  canPractise: boolean;
  busy: boolean;
  onPractiseWeak: () => void;
  onPractiseConcept: (subject: string) => void;
}) {
  const empty = gaps.length === 0 && topics.length === 0;
  return (
    <section className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-semibold text-ink">What to practise next</h2>
        <button
          type="button"
          data-testid="practice-weak-areas"
          disabled={!canPractise}
          onClick={onPractiseWeak}
          className="rounded-full bg-accent px-3 py-1.5 text-xs font-semibold text-white hover:bg-accent-strong disabled:opacity-50"
        >
          Practice weak areas
        </button>
      </div>
      {empty ? (
        <p className="text-sm text-ink-faint">Complete an interview to see gaps to practise.</p>
      ) : (
        <ul className="grid gap-2 sm:grid-cols-2">
          {gaps.map((gap) => (
            <li
              key={gap}
              className="flex items-center justify-between gap-2 rounded-lg border border-line px-3 py-2"
            >
              <span className="text-sm font-medium text-ink">{gap}</span>
              <button
                type="button"
                disabled={busy}
                onClick={() => onPractiseConcept(gap)}
                className="text-xs font-semibold text-accent-ink hover:underline disabled:opacity-50"
              >
                Practice
              </button>
            </li>
          ))}
          {topics
            .filter((topic) => !gaps.includes(topic))
            .map((topic) => (
              <li
                key={topic}
                className="flex items-center justify-between gap-2 rounded-lg border border-line px-3 py-2"
              >
                <span className="text-sm text-ink">{topic}</span>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => onPractiseConcept(topic)}
                  className="text-xs font-semibold text-accent-ink hover:underline disabled:opacity-50"
                >
                  Practice
                </button>
              </li>
            ))}
        </ul>
      )}
      {strengths.length > 0 && (
        <p className="text-xs text-ink-soft">
          <span className="font-semibold text-ink">Demonstrated: </span>
          {strengths.join(", ")}
        </p>
      )}
    </section>
  );
}

function ProjectTile({
  name,
  status,
  tags,
  testId = "project-prep-item",
  onOpen,
}: {
  name: string;
  status: string;
  tags: string[];
  testId?: string;
  onOpen: () => void;
}) {
  const ready = status === "Ready to discuss";
  return (
    <button
      type="button"
      onClick={onOpen}
      data-testid={testId}
      className="flex h-full w-full flex-col items-start gap-2 rounded-lg border border-line bg-surface p-3 text-left transition-colors hover:border-accent/40 hover:bg-mint/40 motion-reduce:transition-none"
    >
      <span className="grid h-8 w-8 place-items-center rounded-md bg-mint text-accent">
        <TopicIcon name={name} />
      </span>
      <span className="line-clamp-2 text-sm font-semibold text-ink">{name}</span>
      <span
        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
          ready ? "bg-mint text-accent-ink" : "bg-highlight/60 text-ink"
        }`}
      >
        {status}
      </span>
      {tags.length > 0 && (
        <span className="flex flex-wrap gap-1">
          {tags.map((tag) => (
            <span key={tag} className="rounded-full bg-page px-1.5 py-0.5 text-[10px] text-ink-soft ring-1 ring-line">
              {tag}
            </span>
          ))}
        </span>
      )}
      <span className="text-xs font-semibold text-accent-ink">Prepare</span>
    </button>
  );
}

function DetailRow({ label, value }: { label: string; value?: string | null }) {
  if (!value || !value.trim()) return null;
  return (
    <div>
      <p className="text-[11px] font-semibold uppercase tracking-wide text-ink-faint">{label}</p>
      <p className="mt-0.5 text-sm text-ink">{value}</p>
    </div>
  );
}

function ProjectDetail({
  project,
  canDefend,
  onDefend,
}: {
  project: PrepProject;
  canDefend: boolean;
  onDefend: () => void;
}) {
  const tags = techTags(project.technologies);
  const missing = project.needs_clarification ?? [];
  return (
    <div className="mt-3 space-y-3">
      <p className="text-[11px] font-semibold text-ink-faint">Claim until defended in an interview</p>
      <DetailRow label="Purpose" value={project.purpose} />
      {tags.length > 0 && (
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wide text-ink-faint">Technologies</p>
          <div className="mt-1 flex flex-wrap gap-1">
            {tags.map((tag) => (
              <span key={tag} className="rounded-full bg-mint px-2 py-0.5 text-[11px] text-accent-ink">
                {tag}
              </span>
            ))}
          </div>
        </div>
      )}
      <DetailRow label="Architecture" value={project.architecture} />
      <DetailRow label="Contribution" value={project.contribution} />
      <DetailRow label="Outcomes" value={project.outcomes} />
      {missing.length > 0 && (
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wide text-ink-faint">
            Missing information
          </p>
          <ul className="mt-1 list-disc space-y-0.5 pl-4 text-sm text-ink">
            {missing.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      )}
      <div className="flex flex-wrap gap-2 pt-1">
        <Link
          to="/onboarding"
          className="rounded-full border border-line px-3 py-1.5 text-xs font-semibold text-ink"
        >
          Edit in Vault
        </Link>
        <button
          type="button"
          data-testid="defend-projects-cta"
          disabled={!canDefend}
          onClick={onDefend}
          className="rounded-full bg-accent px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-50"
        >
          Practice Project Defence
        </button>
      </div>
    </div>
  );
}

function InternshipDetail({
  item,
}: {
  item: NonNullable<ProjectIntelligence["internships"]>[number];
}) {
  const details = item.details ?? {};
  const rows = Object.entries(details).filter(([, value]) => typeof value === "string" && value.trim());
  return (
    <div className="mt-3 space-y-3">
      <p className="text-[11px] font-semibold text-ink-faint">Internship claim</p>
      {rows.length === 0 ? (
        <p className="text-sm text-ink-soft">No further detail is stored for this claim.</p>
      ) : (
        rows.map(([key, value]) => <DetailRow key={key} label={key} value={value} />)
      )}
      <Link
        to="/onboarding"
        className="inline-flex rounded-full border border-line px-3 py-1.5 text-xs font-semibold text-ink"
      >
        Edit in Vault
      </Link>
    </div>
  );
}

function ProfilePanel({
  reviewReady,
  onboardingDone,
  query,
  filter,
  groups,
  pending,
  summary,
  editing,
  draft,
  onQuery,
  onFilter,
  onEdit,
  onCancel,
  onDraft,
  onSave,
  onConfirm,
}: {
  reviewReady: boolean;
  onboardingDone: boolean;
  query: string;
  filter: StatusFilter;
  groups: { label: string; items: ProfileReviewItem[] }[];
  pending: boolean;
  summary?: string;
  editing: boolean;
  draft: string;
  onQuery: (value: string) => void;
  onFilter: (value: StatusFilter) => void;
  onEdit: () => void;
  onCancel: () => void;
  onDraft: (value: string) => void;
  onSave: () => void;
  onConfirm: (itemId: string) => void;
}) {
  const filters: { id: StatusFilter; label: string }[] = [
    { id: "all", label: "All" },
    { id: "confirmed", label: "Confirmed" },
    { id: "needs_clarification", label: "Needs clarification" },
    { id: "not_assessed", label: "Not assessed" },
  ];
  if (!onboardingDone || !reviewReady) {
    return (
      <p className="text-sm text-ink-soft">
        Finish onboarding to validate profile claims.{" "}
        <Link to="/onboarding" className="font-semibold text-accent-ink hover:underline">
          Open onboarding
        </Link>
      </p>
    );
  }
  return (
    <section className="space-y-3">
      <p className="text-xs text-ink-soft">
        Confirming a claim records your verification. It does not mark the skill as assessed.
      </p>
      <div className="flex flex-wrap items-center gap-2">
        <input
          value={query}
          onChange={(event) => onQuery(event.target.value)}
          placeholder="Search claims"
          aria-label="Search profile items"
          className="w-full max-w-xs rounded-full border border-line bg-surface px-3 py-1.5 text-sm text-ink outline-none focus:border-accent"
        />
        <div className="flex flex-wrap gap-1" role="group" aria-label="Filter profile claims">
          {filters.map((item) => (
            <button
              key={item.id}
              type="button"
              aria-pressed={filter === item.id}
              onClick={() => onFilter(item.id)}
              className={`rounded-full px-2.5 py-1 text-[11px] font-semibold ${
                filter === item.id ? "bg-accent text-white" : "bg-page text-ink ring-1 ring-line"
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>
      {summary && (
        <details data-testid="preparation-summary">
          <summary className="cursor-pointer text-xs font-semibold text-ink">Profile summary</summary>
          {editing ? (
            <div className="mt-2">
              <textarea
                value={draft}
                onChange={(event) => onDraft(event.target.value)}
                rows={4}
                className="w-full rounded-md border border-line px-3 py-2 text-sm outline-none focus:border-accent"
              />
              <div className="mt-1 flex gap-2">
                <button type="button" onClick={onCancel} className="text-xs text-ink-soft">
                  Cancel
                </button>
                <button
                  type="button"
                  disabled={pending || !draft.trim()}
                  onClick={onSave}
                  className="text-xs font-semibold text-accent-ink disabled:opacity-40"
                >
                  Save
                </button>
              </div>
            </div>
          ) : (
            <div className="mt-1">
              <p className="whitespace-pre-wrap text-sm text-ink-soft">{summary}</p>
              <button type="button" onClick={onEdit} className="mt-1 text-xs font-semibold text-accent-ink">
                Correct summary
              </button>
            </div>
          )}
        </details>
      )}
      <div className="max-h-80 space-y-3 overflow-y-auto pr-1">
        {groups.length === 0 ? (
          <p className="text-sm text-ink-faint">No matching profile items.</p>
        ) : (
          groups.map((group) => (
            <div key={group.label}>
              <h3 className="text-[11px] font-semibold uppercase tracking-wide text-ink-faint">
                {group.label}
              </h3>
              <ul className="mt-1 divide-y divide-line">
                {group.items.map((item) => (
                  <li key={item.item_id} className="flex flex-wrap items-center justify-between gap-2 py-1.5">
                    <div className="min-w-0">
                      <p className="text-sm text-ink">{item.title}</p>
                      {item.reason && (
                        <p className="text-[11px] text-ink-faint">{item.reason}</p>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-[11px] font-medium text-ink-soft">
                        {statusLabel(item.status)}
                      </span>
                      {item.status !== "confirmed" && (
                        <button
                          type="button"
                          disabled={pending}
                          onClick={() => onConfirm(item.item_id)}
                          className="text-[11px] font-semibold text-accent-ink hover:underline disabled:opacity-40"
                        >
                          Mark as confirmed
                        </button>
                      )}
                      {item.status === "needs_clarification" && (
                        <Link to="/onboarding" className="text-[11px] font-semibold text-ink-soft hover:underline">
                          Fix in vault
                        </Link>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          ))
        )}
      </div>
    </section>
  );
}

function compactStageLabel(id: string) {
  if (id === "assessment") return "Assess";
  if (id === "intelligence") return "Career";
  if (id === "reassess") return "Reassess";
  const stage = FLOW.find((item) => item.id === id);
  return stage ? stage.label : id;
}

function PreparationFlow({ onPractice }: { onPractice: () => void }) {
  const [active, setActive] = useState(0);
  const [paused, setPaused] = useState(false);
  useEffect(() => {
    if (paused) return;
    const timer = window.setInterval(() => {
      setActive((current) => (current + 1) % FLOW.length);
    }, 2000);
    return () => window.clearInterval(timer);
  }, [paused]);

  const stage = FLOW[active];

  function choose(index: number) {
    if (index === active) {
      setPaused((current) => !current);
      return;
    }
    setActive(index);
    setPaused(true);
  }

  return (
    <section
      className="rounded-lg border border-[#E5E7EB] bg-white px-3 py-3 text-[#111111]"
      data-testid="preparation-flow"
      data-paused={paused ? "true" : "false"}
    >
      <div className="flex items-baseline justify-between gap-3">
        <h2 className="text-sm font-semibold text-[#111111]">Continuous preparation</h2>
        <p className="text-[11px] text-[#111111]">Illustration of the cycle</p>
      </div>
      <div className="relative mt-3">
        <div className="pointer-events-none absolute top-[19px] right-[8.333%] left-[8.333%] flex sm:top-[27px]" aria-hidden="true">
          {FLOW.slice(0, -1).map((item, index) => (
            <div key={item.id} className="h-0.5 flex-1 overflow-hidden bg-[#E5E7EB]">
              <div className="prepare-step-fill h-full bg-[#166534]" data-filled={index < active ? "true" : "false"} />
            </div>
          ))}
        </div>
        <ol className="relative grid grid-cols-6">
          {FLOW.map((item, index) => {
            const on = index === active;
            const shown = index < active;
            return (
              <li key={item.id} className="flex flex-col items-center">
                <button
                  type="button"
                  data-stage={item.id}
                  data-active={on ? "true" : "false"}
                  data-shown={shown ? "true" : "false"}
                  aria-current={on ? "step" : undefined}
                  aria-pressed={on}
                  aria-label={item.label}
                  className={`relative z-10 grid h-10 w-10 place-items-center rounded-xl border-2 sm:h-14 sm:w-14 ${
                    on
                      ? "border-[#166534] bg-[#FEFCE8] shadow-[0_6px_16px_rgba(22,101,52,0.14)]"
                      : shown
                        ? "border-[#166534] bg-[#F0FDF4]"
                        : "border-[#E5E7EB] bg-white"
                  }`}
                  onClick={() => choose(index)}
                >
                  <span className={`scale-90 sm:scale-100 ${shown || on ? "" : "opacity-40"}`}>
                    <FlowGlyph id={item.id} />
                  </span>
                  {shown ? (
                    <span className="absolute -top-1 -right-1 grid h-4 w-4 place-items-center rounded-full bg-[#166534] text-white">
                      <svg viewBox="0 0 12 12" className="h-2.5 w-2.5" aria-hidden="true">
                        <path d="M2.2 6.2 4.7 8.7 9.8 3.4" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
                      </svg>
                    </span>
                  ) : null}
                </button>
                <span className={`mt-1 w-full px-0.5 text-center text-[9px] leading-tight tracking-tight text-[#111111] sm:text-[11px] sm:tracking-normal ${on ? "font-semibold" : "font-medium"}`}>
                  <span className="sm:hidden">{compactStageLabel(item.id)}</span>
                  <span className="hidden sm:inline">{item.label}</span>
                </span>
              </li>
            );
          })}
        </ol>
      </div>
      <div key={stage.id} className="prepare-panel mt-3 rounded-lg border border-[#E5E7EB] bg-[#FEFCE8] px-3 py-2">
        <div className="flex items-start justify-between gap-3">
          <p className="text-sm font-semibold text-[#111111]">{stage.label}</p>
          <button type="button" className="text-[11px] font-semibold text-[#166534]" onClick={() => setPaused((current) => !current)}>
            {paused ? "Resume" : "Pause"}
          </button>
        </div>
        <p className="mt-0.5 text-xs leading-snug text-[#111111]">{stage.hint}</p>
        <div className="mt-1.5">
          {stage.id === "practice" ? (
            <button type="button" className="text-xs font-semibold text-[#166534]" onClick={onPractice}>
              Practise this gap
            </button>
          ) : (
            <Link to={stage.href} className="text-xs font-semibold text-[#166534]">
              {stage.id === "assessment" ? "View progress" : stage.id === "reassess" ? "Choose competency" : stage.id === "interview" ? "Open tracks" : "Open Career Readiness"}
            </Link>
          )}
        </div>
      </div>
      <p className="sr-only" aria-live="polite">
        {stage.label}. {stage.hint}
        {paused ? " Paused." : ""}
      </p>
    </section>
  );
}
function FlowGlyph({ id }: { id: string }) {
  const common = {
    viewBox: "0 0 32 32",
    className: "h-8 w-8",
    "aria-hidden": true as const,
  };
  if (id === "interview") {
    return (
      <svg {...common}>
        <rect x="3" y="6" width="18" height="13" rx="3" fill="#F0FDF4" stroke="#166534" strokeWidth="1.6" />
        <path d="M8 19v4l4-4" fill="#F0FDF4" stroke="#166534" strokeWidth="1.6" />
        <circle cx="23" cy="11" r="6" fill="#FACC15" stroke="#166534" strokeWidth="1.4" />
        <path d="M21 11h4M23 9v4" stroke="#111111" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    );
  }
  if (id === "assessment") {
    return (
      <svg {...common}>
        <rect x="7" y="4" width="16" height="22" rx="2" fill="#FFFFFF" stroke="#166534" strokeWidth="1.6" />
        <rect x="11" y="2" width="8" height="4" rx="1" fill="#FACC15" stroke="#166534" strokeWidth="1.2" />
        <path d="M11 13h8M11 17h8M11 21h5" stroke="#166534" strokeWidth="1.4" strokeLinecap="round" />
        <circle cx="23" cy="23" r="6" fill="#FACC15" stroke="#166534" strokeWidth="1.4" />
        <path d="M20.5 23.2 22.2 25l3.4-3.6" fill="none" stroke="#111111" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    );
  }
  if (id === "evidence") {
    return (
      <svg {...common}>
        <path d="M8 4h10l6 6v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z" fill="#F0FDF4" stroke="#166534" strokeWidth="1.6" />
        <path d="M18 4v6h6" fill="#D9F99D" stroke="#166534" strokeWidth="1.4" />
        <path d="M10 16h8M10 20h6" stroke="#166534" strokeWidth="1.4" strokeLinecap="round" />
        <circle cx="22" cy="22" r="6" fill="#FACC15" stroke="#166534" strokeWidth="1.4" />
        <path d="M19.6 22.1 21.3 23.8 24.6 20.2" fill="none" stroke="#111111" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    );
  }
  if (id === "intelligence") {
    return (
      <svg {...common}>
        <circle cx="16" cy="16" r="11" fill="#F0FDF4" stroke="#166534" strokeWidth="1.6" />
        <circle cx="16" cy="16" r="6.5" fill="#FFFFFF" stroke="#65A30D" strokeWidth="1.4" />
        <circle cx="16" cy="16" r="2.4" fill="#FACC15" stroke="#166534" strokeWidth="1.2" />
        <path d="M16 3.5v3.2M16 25.3v3.2M3.5 16h3.2M25.3 16h3.2" stroke="#166534" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    );
  }
  if (id === "practice") {
    return (
      <svg {...common}>
        <path d="M6 24.5h14" stroke="#FACC15" strokeWidth="3" strokeLinecap="round" />
        <path d="M8 22.5 20.5 8.2l3.2 3.2L11.2 25.5 7 26.5z" fill="#F0FDF4" stroke="#166534" strokeWidth="1.5" strokeLinejoin="round" />
        <path d="M18.2 10.4 21.4 13.6" stroke="#65A30D" strokeWidth="1.4" />
        <path d="M22 6.5 25.2 9.7" stroke="#FACC15" strokeWidth="1.6" strokeLinecap="round" />
      </svg>
    );
  }
  return (
    <svg {...common}>
      <path d="M24 8.5A10 10 0 1 0 26.2 18" fill="none" stroke="#166534" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M24 4.5v5h-5" fill="none" stroke="#166534" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="16" cy="16" r="3" fill="#FACC15" stroke="#166534" strokeWidth="1.3" />
    </svg>
  );
}
