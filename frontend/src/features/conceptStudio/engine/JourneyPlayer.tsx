import { useEffect, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../../../context/AuthContext";
import { setStudyUser } from "../catalog/progress";
import { LESSONS, neighborLessons, type LessonRecord } from "../registry";
import { useLessonClock } from "./clock";
import type { JourneyAsideSlot, JourneyContext, JourneyStep } from "./journey";

const control =
  "rounded-md border border-[#E5E7EB] bg-white px-3 py-2 text-sm font-semibold text-[#111111] hover:border-[#166534] disabled:opacity-40";

export type JourneyPlayerProps = {
  record: LessonRecord;
  objective: string;
  steps: JourneyStep[];
  testPrefix?: string;
  startPlaying?: boolean;
  renderStage: (ctx: JourneyContext) => ReactNode;
  renderAside?: JourneyAsideSlot;
  renderArticleExtras?: (ctx: JourneyContext) => ReactNode;
  renderCheckpoint?: (ctx: JourneyContext) => ReactNode;
  takeaways?: JourneyAsideSlot;
};

function resolve(slot: JourneyAsideSlot | undefined, ctx: JourneyContext): ReactNode {
  if (slot == null) return null;
  return typeof slot === "function" ? slot(ctx) : slot;
}

export default function JourneyPlayer({
  record,
  objective,
  steps,
  testPrefix = "lesson",
  startPlaying = false,
  renderStage,
  renderAside,
  renderArticleExtras,
  renderCheckpoint,
  takeaways,
}: JourneyPlayerProps) {
  const { user } = useAuth();
  const neighbors = neighborLessons(record.id);
  const clock = useLessonClock(steps.length, startPlaying);
  const current = steps[clock.step];
  const [navOpen, setNavOpen] = useState(false);
  const domainLessons = LESSONS.filter((lesson) => lesson.domain === record.domain);
  const publishedIndex = LESSONS.filter((lesson) => lesson.status === "published").findIndex(
    (lesson) => lesson.id === record.id,
  );
  const progress = Math.round(((clock.step + clock.progress) / steps.length) * 100);
  const stageId = `${testPrefix}-stage`;
  const ctx: JourneyContext = {
    step: clock.step,
    progress: clock.progress,
    playing: clock.playing,
    speed: clock.speed,
    current,
  };

  useEffect(() => {
    setStudyUser(user?.id ?? null);
  }, [user?.id]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.tagName === "SELECT")) {
        return;
      }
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

  return (
    <div className="space-y-4 text-[#111111]">
      <div className="flex flex-wrap items-center gap-2 text-sm text-[#44403c]">
        <button type="button" className={control} aria-expanded={navOpen} onClick={() => setNavOpen((open) => !open)}>
          {navOpen ? "Hide lessons" : "Lessons"}
        </button>
        <Link to="/concept-studio" className="font-semibold text-[#166534] hover:underline">
          Concept Studio
        </Link>
        <span>/</span>
        <span>{record.domain}</span>
        <span>/</span>
        <span>{record.module}</span>
        <span>/</span>
        <span className="font-semibold text-[#111111]">{record.title}</span>
      </div>

      {navOpen && (
        <nav className="rounded-xl border border-[#E5E7EB] bg-white p-3" aria-label={`${record.domain} lessons`}>
          <div className="grid gap-1 sm:grid-cols-2 lg:grid-cols-3">
            {domainLessons.map((lesson) =>
              lesson.status === "published" ? (
                <Link
                  key={lesson.id}
                  to={`/concept-studio/lessons/${lesson.id}`}
                  className={`rounded-md px-3 py-2 text-sm font-semibold ${
                    lesson.id === record.id ? "bg-[#166534] text-white" : "text-[#111111] hover:bg-[#F0FDF4]"
                  }`}
                  onClick={() => setNavOpen(false)}
                >
                  {lesson.title}
                </Link>
              ) : (
                <p key={lesson.id} className="rounded-md px-3 py-2 text-sm text-[#78716c]">
                  {lesson.title} · Not published
                </p>
              ),
            )}
          </div>
        </nav>
      )}

      <header className="flex flex-wrap items-end justify-between gap-3 border-b border-[#E5E7EB] pb-4">
        <div className="max-w-3xl">
          <h1 className="text-4xl font-semibold tracking-tight text-[#111111]">{record.title}</h1>
          <p className="mt-1 text-base leading-7 text-[#44403c]">{objective}</p>
        </div>
        <p className="text-sm font-semibold text-[#111111]">
          Lesson {publishedIndex >= 0 ? publishedIndex + 1 : "—"} of 100 · {record.minutes} min
        </p>
      </header>

      <div className="grid min-w-0 items-start gap-5 xl:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="min-w-0 space-y-4">
          <div
            id={stageId}
            data-testid={stageId}
            className="overflow-hidden rounded-xl border border-[#E5E7EB] bg-white shadow-[0_1px_0_rgba(17,17,17,0.04)]"
          >
            <div className="h-[min(70vw,560px)] min-h-[300px] w-full min-w-0 bg-[#FAFAF8]">{renderStage(ctx)}</div>
            <div className="flex flex-wrap items-center gap-2 border-t border-[#E5E7EB] bg-white px-3 py-3">
              <button type="button" className={control} data-testid={`${testPrefix}-replay`} onClick={clock.replay}>
                Replay
              </button>
              <button type="button" className={control} data-testid={`${testPrefix}-pause`} onClick={clock.toggle}>
                {clock.playing ? "Pause" : "Play"}
              </button>
              <button
                type="button"
                className={control}
                data-testid={`${testPrefix}-prev`}
                disabled={clock.step === 0}
                onClick={clock.prev}
              >
                Previous
              </button>
              <button
                type="button"
                className="rounded-md bg-[#166534] px-3 py-2 text-sm font-semibold text-white disabled:opacity-40"
                data-testid={`${testPrefix}-next`}
                disabled={clock.step === steps.length - 1}
                onClick={clock.next}
              >
                Next
              </button>
              {([0.5, 1, 1.5] as const).map((rate) => (
                <button
                  key={rate}
                  type="button"
                  className={control}
                  aria-pressed={clock.speed === rate}
                  onClick={() => clock.setSpeed(rate)}
                >
                  {rate}×
                </button>
              ))}
              <button type="button" className={control} data-testid={`${testPrefix}-fullscreen`} onClick={fullscreen}>
                Full screen
              </button>
              <p className="text-sm font-medium text-[#111111]" data-testid={`${testPrefix}-step-label`}>
                {clock.step + 1}. {current.title}
              </p>
            </div>
          </div>

          <div
            className="flex max-w-full gap-2 overflow-x-auto overscroll-x-contain scroll-mt-28 pb-1 [-webkit-overflow-scrolling:touch]"
            data-testid={`${testPrefix}-timeline`}
          >
            {steps.map((item, index) => (
              <button
                key={item.id}
                type="button"
                data-testid={`${testPrefix}-step-${item.id}`}
                aria-current={index === clock.step}
                onClick={() => clock.jump(index)}
                className={`shrink-0 rounded-full border px-3 py-2 text-sm font-semibold ${
                  index === clock.step
                    ? "border-[#166534] bg-[#166534] text-white"
                    : "border-[#E5E7EB] bg-white text-[#111111]"
                }`}
              >
                {index + 1}. {item.title}
              </button>
            ))}
          </div>

          <article className="space-y-3">
            <p className="text-sm font-semibold uppercase tracking-[0.12em] text-[#166534]">{current.chapter}</p>
            <h2 className="text-2xl font-semibold text-[#111111]">{current.title}</h2>
            <p className="text-base font-medium leading-7 text-[#111111]" data-testid={`${testPrefix}-caption`}>
              {current.lead}
            </p>
            <p className="max-w-3xl text-base leading-7 text-[#44403c]">{current.body}</p>
            <p className="text-sm leading-6 text-[#111111]">
              <span className="font-semibold">Look at: </span>
              {current.look}
            </p>
            {current.formula ? (
              <p
                className="rounded-md bg-[#F0FDF4] px-3 py-2 font-mono text-sm leading-6 text-[#111111]"
                data-testid={`${testPrefix}-formula`}
              >
                {current.formula}
              </p>
            ) : null}
            {renderArticleExtras?.(ctx)}
          </article>

          <div className="h-1.5 overflow-hidden rounded-full bg-[#E5E7EB]">
            <div className="h-full bg-[#166534] transition-[width] duration-300" style={{ width: `${progress}%` }} />
          </div>
        </div>

        <aside className="space-y-3 xl:sticky xl:top-24">
          {resolve(renderAside, ctx)}
          {resolve(takeaways, ctx)}
          <button
            type="button"
            className="w-full rounded-md bg-[#FACC15] px-4 py-3 text-left text-sm font-semibold text-[#111111]"
            onClick={() => clock.jump(steps.length - 1)}
          >
            Checkpoint: Check your understanding
          </button>
        </aside>
      </div>

      {renderCheckpoint?.(ctx)}

      <nav
        className="flex flex-wrap justify-between gap-3 border-t border-[#E5E7EB] pt-4 text-sm font-semibold"
        data-testid="lesson-neighbors"
      >
        {neighbors.previous ? (
          <Link to={`/concept-studio/lessons/${neighbors.previous.id}`} className="text-[#166534]">
            Previous · {neighbors.previous.title}
          </Link>
        ) : (
          <span className="text-[#a8a29e]">No previous lesson</span>
        )}
        {neighbors.next ? (
          <Link to={`/concept-studio/lessons/${neighbors.next.id}`} className="text-[#166534]">
            Next lesson · {neighbors.next.title}
          </Link>
        ) : (
          <span className="text-[#a8a29e]">No next lesson</span>
        )}
      </nav>
    </div>
  );
}

export { control as journeyControlClass };
