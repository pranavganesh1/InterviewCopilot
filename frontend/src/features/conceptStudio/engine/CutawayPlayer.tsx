import { useCallback, useMemo, useState } from "react";
import { markStudied } from "../catalog/progress";
import { lessonById } from "../registry";
import LearningWorkspace, { type WorkspaceContext } from "../story/LearningWorkspace";
import { sceneForLesson } from "../story/scenes";
import type { CutawaySpec } from "./cutaway";
import type { JourneyStep } from "./journey";

export default function CutawayPlayer({ spec }: { spec: CutawaySpec }) {
  const record = lessonById(spec.id);
  const [picked, setPicked] = useState<number | null>(null);

  const objectives = useMemo(
    () => [
      `How ${record?.title ?? "this concept"} works inside a real system`,
      "What changes when you adjust the control",
      "One failure mode to watch for",
    ],
    [record?.title],
  );
  const steps: JourneyStep[] = useMemo(
    () =>
      spec.steps.map((step, index) => ({
        id: step.id,
        chapter: index === 0 ? "Real-world start" : record?.module ?? "Concept",
        title: step.title,
        lead: step.caption,
        body: step.body,
        look: step.caption,
        formula: null,
        objectives: index === 0 ? objectives : undefined,
      })),
    [spec.steps, record?.module, objectives],
  );

  const buildScene = useCallback(
    (ctx: { step: number; progress: number; choice: Record<string, string> }) =>
      sceneForLesson(spec.id, { step: ctx.step, progress: ctx.progress, choice: ctx.choice }),
    [spec.id],
  );

  if (!record) return null;

  return (
    <LearningWorkspace
      record={record}
      objective={`See how ${record.title.toLowerCase()} works inside a real system.`}
      steps={steps}
      testPrefix="lesson"
      startPlaying={false}
      choices={spec.choices}
      objectives={objectives}
      buildScene={buildScene}
      renderAside={(ctx: WorkspaceContext) => {
        const view = spec.present(ctx.choice, ctx.step);
        return (
          <section className="rounded-lg border border-[#E5E7EB] bg-[#FAFAF8] p-3">
            <h3 className="text-sm font-semibold text-[#166534]">Live readouts</h3>
            <dl className="mt-2 space-y-1 text-sm">
              {view.readouts.map((item) => (
                <div key={item.label} className="flex justify-between gap-2" data-testid={`lesson-readout-${item.label}`}>
                  <dt className="text-[#78716c]">{item.label}</dt>
                  <dd className="font-semibold">{item.value}</dd>
                </div>
              ))}
            </dl>
            <p className="mt-2 text-sm leading-6" data-testid="lesson-note">
              {view.note}
            </p>
          </section>
        );
      }}
      takeaways={(ctx: WorkspaceContext) => {
        const view = spec.present(ctx.choice, ctx.step);
        return (
          <section>
            <h3 className="text-sm font-semibold">Key takeaways</h3>
            <ul className="mt-1 list-disc space-y-1 pl-5 text-sm leading-6">
              <li>{view.overlay.headline}</li>
              <li>{view.overlay.detail}</li>
              <li>{view.note}</li>
            </ul>
          </section>
        );
      }}
      renderCheckpoint={() => (
        <section className="space-y-3 rounded-lg border border-[#E5E7EB] bg-[#FEFCE8] p-3" data-testid="lesson-checkpoint">
          <h3 className="text-sm font-semibold">Checkpoint</h3>
          <p className="text-sm leading-6">{spec.checkpoint.prompt}</p>
          <div className="flex flex-col gap-2">
            {spec.checkpoint.options.map((option, index) => (
              <button
                key={option}
                type="button"
                onClick={() => {
                  setPicked(index);
                  if (index === spec.checkpoint.answer) markStudied(spec.id);
                }}
                className={`rounded-md border px-3 py-2 text-left text-sm ${
                  picked === index ? "border-[#166534] bg-white" : "border-[#E5E7EB] bg-white"
                }`}
              >
                {option}
              </button>
            ))}
          </div>
          {picked != null ? (
            <p className="text-sm leading-6" data-testid="lesson-checkpoint-result">
              {picked === spec.checkpoint.answer ? "That matches the lesson. " : "That does not match the lesson. "}
              {spec.checkpoint.explain}
            </p>
          ) : null}
        </section>
      )}
    />
  );
}
