import { useMemo, useState } from "react";
import ComputerScene from "../assets/computer/ComputerScene";
import ProcessFloor from "../assets/process-floor/ProcessFloor";
import { markStudied } from "../catalog/progress";
import { lessonById } from "../registry";
import {
  PAGING_EXAMPLE_VA,
  PAGING_OFFSET_BITS,
  PAGING_TABLE,
  translateAddress,
} from "../simulations/paging";
import type { CutawaySpec } from "./cutaway";
import { lerpCamera, type Camera } from "./clock";
import JourneyPlayer, { journeyControlClass } from "./JourneyPlayer";
import type { JourneyStep } from "./journey";

const NEUTRAL = translateAddress({
  virtualAddress: PAGING_EXAMPLE_VA,
  offsetBits: PAGING_OFFSET_BITS,
  pageTable: PAGING_TABLE,
});

/** Premium journey shell around existing cutaway / process-floor lessons. */
export default function CutawayPlayer({ spec }: { spec: CutawaySpec }) {
  const record = lessonById(spec.id);
  const [choice, setChoice] = useState<Record<string, string>>(() =>
    Object.fromEntries(spec.choices.map((item) => [item.id, item.defaultId])),
  );
  const [picked, setPicked] = useState<number | null>(null);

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
      })),
    [spec.steps, record?.module],
  );

  if (!record) return null;

  return (
    <JourneyPlayer
      record={record}
      objective={`See how ${record.title.toLowerCase()} works inside a real system.`}
      steps={steps}
      testPrefix="lesson"
      startPlaying={false}
      renderStage={(ctx) => {
        const step = spec.steps[ctx.step];
        const previous: Camera = ctx.step === 0 ? spec.steps[0].camera : spec.steps[ctx.step - 1].camera;
        const camera = lerpCamera(previous, step.camera, ctx.progress);
        const open = ctx.step === 0 ? 0 : ctx.step === 1 ? ctx.progress : 1;
        const token = ctx.step < 2 ? 0 : Math.min(1, ctx.progress);
        const view = spec.present(choice, ctx.step);
        return (
          <div className="h-full w-full">
            {view.floor ? (
              <ProcessFloor camera={camera} progress={ctx.progress} floor={view.floor} />
            ) : (
              <ComputerScene
                camera={camera}
                open={open}
                token={token}
                showSplit={false}
                result={{ ...NEUTRAL, frame: null, fault: false }}
                overlay={view.overlay}
                screen={view.screen}
              />
            )}
          </div>
        );
      }}
      renderAside={(ctx) => {
        const view = spec.present(choice, ctx.step);
        return (
          <section className="rounded-xl border border-[#E5E7EB] bg-white p-4">
            <h2 className="text-lg font-semibold text-[#166534]">Interactive simulation</h2>
            <div className="mt-3 space-y-3">
              {spec.choices.map((item) => (
                <div key={item.id} className="space-y-2">
                  <h3 className="text-sm font-semibold text-[#111111]">{item.label}</h3>
                  <div className="flex flex-wrap gap-2">
                    {item.options.map((option) => (
                      <button
                        key={option.id}
                        type="button"
                        data-testid={`lesson-choice-${item.id}-${option.id}`}
                        onClick={() => setChoice((current) => ({ ...current, [item.id]: option.id }))}
                        className={`rounded-md border px-2.5 py-1.5 text-xs font-semibold ${
                          choice[item.id] === option.id
                            ? "border-[#166534] bg-[#F0FDF4] text-[#111111]"
                            : "border-[#E5E7EB] bg-white text-[#111111]"
                        }`}
                      >
                        {option.label}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
            <dl className="mt-4 space-y-2 text-sm text-[#111111]">
              {view.readouts.map((item) => (
                <div
                  key={item.label}
                  className="flex justify-between gap-3 rounded-md border border-[#E5E7EB] px-3 py-2"
                  data-testid={`lesson-readout-${item.label}`}
                >
                  <dt className="text-[#78716c]">{item.label}</dt>
                  <dd className="font-semibold">{item.value}</dd>
                </div>
              ))}
            </dl>
            <p className="mt-3 text-sm leading-6 text-[#111111]" data-testid="lesson-note">
              {view.note}
            </p>
          </section>
        );
      }}
      takeaways={(ctx) => {
        const view = spec.present(choice, ctx.step);
        return (
          <section className="rounded-xl border border-[#E5E7EB] bg-white p-4">
            <h2 className="text-lg font-semibold text-[#111111]">Key takeaways</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-6 text-[#111111]">
              <li>{view.overlay.headline}</li>
              <li>{view.overlay.detail}</li>
              <li>{view.note}</li>
            </ul>
          </section>
        );
      }}
      renderCheckpoint={() => (
        <section className="space-y-4 rounded-xl border border-[#E5E7EB] bg-[#FEFCE8] p-5" data-testid="lesson-checkpoint">
          <h3 className="text-base font-semibold text-[#111111]">Checkpoint</h3>
          <p className="text-base leading-7 text-[#111111]">{spec.checkpoint.prompt}</p>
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
          {picked != null && (
            <p className="text-sm leading-6 text-[#111111]" data-testid="lesson-checkpoint-result">
              {picked === spec.checkpoint.answer ? "That matches the lesson. " : "That does not match the lesson. "}
              {spec.checkpoint.explain}
            </p>
          )}
          <p className="text-sm text-[#44403c]">This check is study practice. It is not an interview result.</p>
          <button type="button" className={journeyControlClass} onClick={() => setPicked(null)}>
            Clear answer
          </button>
        </section>
      )}
    />
  );
}
