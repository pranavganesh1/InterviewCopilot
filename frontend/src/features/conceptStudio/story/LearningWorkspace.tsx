import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../../../context/AuthContext";
import { isStudied, setStudyUser, studiedIds } from "../catalog/progress";
import { LESSONS, domains, neighborLessons, type LessonRecord } from "../registry";
import { useLessonClock } from "../engine/clock";
import type { JourneyAsideSlot, JourneyContext, JourneyStep } from "../engine/journey";
import SceneRenderer from "./SceneRenderer";
import { TokenGlyph } from "./assets/catalog";
import type { SceneGraph } from "./types";
import { validateScene } from "./validate";

const control =
  "rounded-md border border-[#E5E7EB] bg-white px-2.5 py-1.5 text-sm font-semibold text-[#111111] hover:border-[#166534] disabled:opacity-40";

export type WorkspaceContext = JourneyContext & { choice: Record<string, string> };

function resolve(slot: JourneyAsideSlot | ((ctx: WorkspaceContext) => ReactNode) | undefined, ctx: WorkspaceContext): ReactNode {
  if (slot == null) return null;
  return typeof slot === "function" ? slot(ctx) : slot;
}

export type LearningWorkspaceProps = {
  record: LessonRecord;
  objective: string;
  steps: JourneyStep[];
  testPrefix?: string;
  startPlaying?: boolean;
  buildScene: (ctx: JourneyContext & { choice: Record<string, string> }) => SceneGraph;
  choices?: Array<{
    id: string;
    label: string;
    defaultId: string;
    options: Array<{ id: string; label: string }>;
  }>;
  objectives?: string[];
  renderAside?: JourneyAsideSlot | ((ctx: WorkspaceContext) => ReactNode);
  renderCheckpoint?: (ctx: WorkspaceContext) => ReactNode;
  takeaways?: JourneyAsideSlot | ((ctx: WorkspaceContext) => ReactNode);
};

export default function LearningWorkspace({
  record,
  objective,
  steps,
  testPrefix = "lesson",
  startPlaying = true,
  buildScene,
  choices = [],
  objectives: objectivesProp,
  renderAside,
  renderCheckpoint,
  takeaways,
}: LearningWorkspaceProps) {
  const { user } = useAuth();
  const neighbors = neighborLessons(record.id);
  const clock = useLessonClock(steps.length, startPlaying);
  const current = steps[clock.step];
  const [navOpen, setNavOpen] = useState(true);
  const [openDomains, setOpenDomains] = useState<Record<string, boolean>>(() => ({ [record.domain]: true }));
  const [choice, setChoice] = useState<Record<string, string>>(() =>
    Object.fromEntries(choices.map((c) => [c.id, c.defaultId])),
  );
  const prevCamera = useRef(buildScene({ step: 0, progress: 1, playing: false, speed: 1, current: steps[0], choice }).camera);
  const stageId = `${testPrefix}-stage`;

  const courseStructure = useMemo(() => {
    return domains().map((domain) => {
      const domainLessons = LESSONS.filter((l) => l.domain === domain && l.status === "published");
      const modules = new Map<string, LessonRecord[]>();
      for (const lesson of domainLessons) {
        const list = modules.get(lesson.module) ?? [];
        list.push(lesson);
        modules.set(lesson.module, list);
      }
      return { domain, lessons: domainLessons, modules: [...modules.entries()], total: domainLessons.length };
    });
  }, []);

  const ctx: WorkspaceContext = {
    step: clock.step,
    progress: clock.progress,
    playing: clock.playing,
    speed: clock.speed,
    current,
    choice,
  };

  const graph = useMemo(
    () => buildScene(ctx),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [clock.step, clock.progress, choice, buildScene],
  );

  useEffect(() => {
    prevCamera.current = graph.camera;
  }, [clock.step, graph.camera]);

  useEffect(() => {
    setStudyUser(user?.id ?? null);
  }, [user?.id]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.tagName === "SELECT")) return;
      if (event.key === "ArrowRight") clock.next();
      if (event.key === "ArrowLeft") clock.prev();
      if (event.key === " ") {
        event.preventDefault();
        clock.toggle();
      }
      if (event.key === "r" || event.key === "R") clock.replay();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [clock]);

  function fullscreen() {
    const node = document.getElementById(stageId);
    if (!node) return;
    if (document.fullscreenElement) void document.exitFullscreen();
    else void node.requestFullscreen();
  }

  const issues = import.meta.env.DEV ? validateScene(graph) : [];
  const publishedIndex = LESSONS.filter((l) => l.status === "published").findIndex((l) => l.id === record.id);
  const lessonNumber = publishedIndex >= 0 ? publishedIndex + 1 : 0;
  const objectives =
    objectivesProp ??
    steps.find((s) => s.objectives?.length)?.objectives ??
    [objective].filter(Boolean);
  const studiedSet = new Set(studiedIds());
  const studiedCount = studiedSet.size;
  const courseTree = courseStructure.map((entry) => ({
    ...entry,
    studied: entry.lessons.filter((l) => studiedSet.has(l.id)).length,
  }));

  return (
    <div
      className="story-workspace flex min-h-[calc(100dvh-3.5rem)] flex-col bg-white text-[#111111]"
      data-testid={`${testPrefix}-workspace`}
      data-layout="desktop"
    >
      <div
        className={`grid min-h-0 flex-1 ${
          navOpen
            ? "lg:grid-cols-[14.5rem_minmax(0,1fr)_21rem] xl:grid-cols-[15.5rem_minmax(0,1fr)_22rem]"
            : "lg:grid-cols-[minmax(0,1fr)_21rem] xl:grid-cols-[minmax(0,1fr)_22rem]"
        }`}
      >
        {navOpen ? (
          <aside className="hidden min-h-0 overflow-y-auto border-r border-[#E5E7EB] bg-white lg:block" aria-label="Course">
            <div className="sticky top-0 z-10 border-b border-[#E5E7EB] bg-white px-3 py-3">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#166534]">Course</p>
              <p className="mt-1 text-sm font-semibold text-[#111111]">
                Progress {studiedCount} / 100
              </p>
              <button type="button" className={`${control} mt-2 w-full`} onClick={() => setNavOpen(false)}>
                Hide course
              </button>
            </div>
            <nav className="p-2">
              {courseTree.map(({ domain, modules, total, studied }) => {
                const open = openDomains[domain] ?? domain === record.domain;
                return (
                  <div key={domain} className="mb-1">
                    <button
                      type="button"
                      className={`flex w-full items-center gap-2 rounded-md px-2 py-2 text-left text-sm font-semibold ${
                        domain === record.domain ? "bg-[#F0FDF4] text-[#166534]" : "text-[#111111] hover:bg-[#FAFAF8]"
                      }`}
                      style={domain === record.domain ? { boxShadow: "inset 3px 0 0 #166534" } : undefined}
                      onClick={() => setOpenDomains((prev) => ({ ...prev, [domain]: !open }))}
                      aria-expanded={open}
                    >
                      <span className="inline-block h-3 w-3 shrink-0 rounded-sm border border-[#A8A29E] bg-[#E7E5E4]" aria-hidden />
                      <span className="min-w-0 flex-1 truncate">{domain}</span>
                      <span className="text-[10px] font-medium text-[#78716C]">
                        {studied}/{total}
                      </span>
                    </button>
                    {open
                      ? modules.map(([module, lessons]) => (
                          <div key={module} className="ml-3 mt-1 border-l border-[#E5E7EB] pl-2">
                            <p className="px-1 py-1 text-[10px] font-semibold uppercase tracking-wide text-[#78716C]">{module}</p>
                            <ul>
                              {lessons.map((lesson) => (
                                <li key={lesson.id}>
                                  <Link
                                    to={`/concept-studio/lessons/${lesson.id}`}
                                    className={`mb-0.5 block rounded-md px-2 py-1.5 text-sm ${
                                      lesson.id === record.id
                                        ? "bg-[#166534] font-semibold text-white"
                                        : "font-medium text-[#111111] hover:bg-[#F0FDF4]"
                                    }`}
                                  >
                                    <span className="flex items-center justify-between gap-1">
                                      <span className="truncate">{lesson.title}</span>
                                      {isStudied(lesson.id) ? (
                                        <span className="text-[10px] text-[#65A30D]" aria-label="studied">
                                          ✓
                                        </span>
                                      ) : null}
                                    </span>
                                  </Link>
                                </li>
                              ))}
                            </ul>
                          </div>
                        ))
                      : null}
                  </div>
                );
              })}
            </nav>
          </aside>
        ) : null}

        <section className="flex min-h-0 min-w-0 flex-col bg-[#FAFAF8]">
          <div className="flex flex-wrap items-center gap-2 border-b border-[#E5E7EB] bg-white px-4 py-2">
            {!navOpen ? (
              <button type="button" className={control} onClick={() => setNavOpen(true)}>
                Course
              </button>
            ) : null}
            <p className="text-sm text-[#78716C]">
              <Link to="/concept-studio" className="font-semibold text-[#166534] hover:underline">
                Concept Studio
              </Link>
              <span className="mx-1">/</span>
              <span>
                {record.domain} / Lesson {lessonNumber || "—"}
              </span>
            </p>
            <span className="ml-auto text-xs font-semibold text-[#44403C]">{record.minutes} min</span>
          </div>

          <div className="px-4 pt-3">
            <h1 className="text-2xl font-semibold tracking-tight text-[#111111] sm:text-3xl">{record.title}</h1>
            <p className="mt-1 max-w-3xl text-sm leading-6 text-[#44403C]">{objective}</p>
          </div>

          <div
            id={stageId}
            data-testid={stageId}
            className="relative mx-4 mt-3 flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border border-[#E5E7EB] bg-[#F7FBF8]"
          >
            {graph.hud.length > 0 ? (
              <div className="absolute left-3 top-3 z-10 flex flex-wrap gap-2" data-testid={`${testPrefix}-hud`}>
                {graph.hud.map((item) => (
                  <div
                    key={item.id}
                    className={`rounded-md border px-2 py-1 text-[10px] font-semibold uppercase tracking-wide ${
                      item.hot ? "border-[#FACC15] bg-[#FEFCE8]" : "border-[#E5E7EB] bg-white/95"
                    }`}
                  >
                    <span className="text-[#78716C]">{item.label}: </span>
                    <span className="text-[#111111]">{item.value}</span>
                  </div>
                ))}
              </div>
            ) : null}

            <div className="absolute right-3 top-3 z-10 flex gap-2">
              <button type="button" className={control} data-testid={`${testPrefix}-replay`} onClick={clock.replay}>
                Replay
              </button>
              <button type="button" className={control} data-testid={`${testPrefix}-pause`} onClick={clock.toggle}>
                {clock.playing ? "Pause" : "Play"}
              </button>
              <button type="button" className={control} data-testid={`${testPrefix}-fullscreen`} onClick={fullscreen}>
                Full screen
              </button>
            </div>

            <div className="min-h-[300px] flex-1 sm:min-h-[400px] lg:min-h-[480px] xl:min-h-[540px]">
              <SceneRenderer graph={graph} previousCamera={prevCamera.current} progress={clock.progress} />
            </div>

            {graph.legend.length > 0 ? (
              <div className="flex flex-wrap gap-3 px-3 pb-2 text-xs text-[#44403C]">
                {graph.legend.map((item) => (
                  <span key={item.id} className="inline-flex items-center gap-1.5">
                    <svg width="16" height="16" viewBox="-10 -10 20 20" aria-hidden>
                      <TokenGlyph art={item.art} />
                    </svg>
                    {item.label}
                  </span>
                ))}
              </div>
            ) : null}
          </div>

          <div className="mx-4 mb-4 mt-3 rounded-xl border border-[#E5E7EB] bg-white p-3" data-testid={`${testPrefix}-timeline`}>
            <div className="relative px-1 pt-1">
              <div className="absolute left-4 right-4 top-[1.15rem] h-0.5 bg-[#E5E7EB]" aria-hidden />
              <div
                className="absolute left-4 top-[1.15rem] h-0.5 bg-[#166534] transition-all"
                style={{
                  width: `calc(${(clock.step / Math.max(1, steps.length - 1)) * 100}% - 0px)`,
                  maxWidth: "calc(100% - 2rem)",
                }}
                aria-hidden
              />
              <div className="relative flex justify-between gap-1 overflow-x-auto">
                {steps.map((item, index) => (
                  <button
                    key={item.id}
                    type="button"
                    data-testid={`${testPrefix}-step-${item.id}`}
                    aria-current={index === clock.step}
                    onClick={() => clock.jump(index)}
                    className="flex min-w-[3.25rem] flex-col items-center gap-1"
                  >
                    <span
                      className={`flex h-7 w-7 items-center justify-center rounded-full text-xs font-bold ${
                        index === clock.step
                          ? "bg-[#166534] text-white"
                          : index < clock.step
                            ? "border-2 border-[#65A30D] bg-[#F0FDF4] text-[#166534]"
                            : "border border-[#E5E7EB] bg-white text-[#111111]"
                      }`}
                    >
                      {index + 1}
                    </span>
                    <span className="max-w-[4.5rem] truncate text-center text-[10px] font-medium text-[#78716C]">{item.title}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </section>

        <aside className="flex min-h-0 flex-col overflow-y-auto border-t border-[#E5E7EB] bg-white p-4 lg:border-l lg:border-t-0" aria-label="Explanation">
          <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#166534]">
            Step {clock.step + 1} / {steps.length}: {current.title}
          </p>
          <h2 className="mt-2 text-lg font-semibold leading-snug text-[#111111]">{current.lead}</h2>
          <p className="mt-2 text-sm leading-6 text-[#44403C]">{current.body}</p>
          {current.look ? <p className="mt-2 text-sm leading-6 text-[#166534]">{current.look}</p> : null}
          {current.formula ? (
            <pre className="mt-3 overflow-x-auto rounded-lg border border-[#E5E7EB] bg-[#FAFAF8] p-3 text-xs font-mono text-[#111111]">
              {current.formula}
            </pre>
          ) : null}

          <div className="mt-4 rounded-lg border border-[#BBF7D0] bg-[#F0FDF4] p-3" data-testid={`${testPrefix}-live-state`}>
            <p className="text-xs font-semibold uppercase tracking-wide text-[#166534]">Live state</p>
            <div className="mt-2 space-y-2">{resolve(renderAside, ctx)}</div>
          </div>

          {choices.map((c) => (
            <div key={c.id} className="mt-4">
              <p className="text-xs font-semibold text-[#78716C]">{c.label}</p>
              <div className="mt-1 flex flex-wrap gap-1.5">
                {c.options.map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    data-testid={`lesson-choice-${c.id}-${opt.id}`}
                    className={`rounded-md border px-2.5 py-1.5 text-xs font-semibold ${
                      choice[c.id] === opt.id
                        ? "border-[#166534] bg-[#166534] text-white"
                        : "border-[#E5E7EB] bg-white text-[#111111]"
                    }`}
                    onClick={() => setChoice((prev) => ({ ...prev, [c.id]: opt.id }))}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>
          ))}

          <div className="mt-4 flex flex-wrap gap-2">
            <button type="button" className={control} data-testid={`${testPrefix}-prev`} disabled={clock.step === 0} onClick={clock.prev}>
              Previous
            </button>
            <button
              type="button"
              className="rounded-md bg-[#166534] px-4 py-2 text-sm font-semibold text-white disabled:opacity-40"
              data-testid={`${testPrefix}-next`}
              disabled={clock.step === steps.length - 1}
              onClick={clock.next}
            >
              {clock.step === steps.length - 1 ? "Done" : "Next step →"}
            </button>
            {([0.5, 1, 1.5] as const).map((rate) => (
              <button key={rate} type="button" className={control} aria-pressed={clock.speed === rate} onClick={() => clock.setSpeed(rate)}>
                {rate}×
              </button>
            ))}
          </div>

          {objectives.length > 0 ? (
            <div className="mt-6">
              <p className="text-sm font-semibold text-[#111111]">You&apos;ll learn</p>
              <ul className="mt-2 space-y-2">
                {objectives.map((item, index) => {
                  const done = index <= clock.step;
                  return (
                    <li key={item} className="flex items-start gap-2 text-sm text-[#44403C]">
                      <span
                        className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-sm border text-[10px] ${
                          done ? "border-[#166534] bg-[#166534] text-white" : "border-[#D6D3D1] bg-white"
                        }`}
                        aria-hidden
                      >
                        {done ? "✓" : ""}
                      </span>
                      {item}
                    </li>
                  );
                })}
              </ul>
            </div>
          ) : null}

          <div className="mt-4 space-y-2">{resolve(takeaways, ctx)}</div>
          {renderCheckpoint ? <div className="mt-4">{renderCheckpoint(ctx)}</div> : null}

          {issues.length > 0 ? (
            <div className="mt-4 rounded-md border border-[#FACC15] bg-[#FEFCE8] p-2 text-xs">{issues.map((i) => i.message).join("; ")}</div>
          ) : null}

          <div className="mt-auto flex gap-2 pt-6 text-sm">
            {neighbors.previous ? (
              <Link className="font-semibold text-[#166534] hover:underline" to={`/concept-studio/lessons/${neighbors.previous.id}`}>
                ← {neighbors.previous.title}
              </Link>
            ) : null}
            {neighbors.next ? (
              <Link className="ml-auto font-semibold text-[#166534] hover:underline" to={`/concept-studio/lessons/${neighbors.next.id}`}>
                {neighbors.next.title} →
              </Link>
            ) : null}
          </div>
        </aside>
      </div>
    </div>
  );
}
