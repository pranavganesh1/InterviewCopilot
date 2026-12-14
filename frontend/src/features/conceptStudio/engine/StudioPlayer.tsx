import { useState, type ReactNode } from "react";
import NetworkPath from "../assets/network/NetworkPath";
import StructureBench from "../assets/structure/StructureBench";
import TableHall from "../assets/table/TableHall";
import ModelLab from "../assets/model/ModelLab";
import DataHall from "../assets/datahall/DataHall";
import ServiceTown from "../assets/service/ServiceTown";
import DeliveryLine from "../assets/delivery/DeliveryLine";
import { markStudied } from "../catalog/progress";
import { lessonById } from "../registry";
import JourneyPlayer, { journeyControlClass } from "./JourneyPlayer";
import type { StudioSpec } from "./studio";

function Stage({
  environment,
  picture,
  progress,
}: {
  environment: StudioSpec["environment"];
  picture: Record<string, string | number | boolean | null | string[]>;
  progress: number;
}) {
  switch (environment) {
    case "network":
      return <NetworkPath picture={picture} progress={progress} />;
    case "structure":
      return <StructureBench picture={picture} progress={progress} />;
    case "table":
      return <TableHall picture={picture} progress={progress} />;
    case "model":
      return <ModelLab picture={picture} progress={progress} />;
    case "datahall":
      return <DataHall picture={picture} progress={progress} />;
    case "service":
      return <ServiceTown picture={picture} progress={progress} />;
    case "delivery":
      return <DeliveryLine picture={picture} progress={progress} />;
    default:
      return null;
  }
}

export default function StudioPlayer({ spec }: { spec: StudioSpec }) {
  const record = lessonById(spec.id);
  const [choice, setChoice] = useState<Record<string, string>>(() =>
    Object.fromEntries(spec.choices.map((item) => [item.id, item.defaultId])),
  );
  const [picked, setPicked] = useState<number | null>(null);

  if (!record) return null;

  return (
    <JourneyPlayer
      record={record}
      objective={spec.objective}
      steps={spec.steps}
      testPrefix="lesson"
      startPlaying={false}
      renderStage={(ctx) => {
        const view = spec.present(choice, ctx.step, ctx.progress);
        return (
          <div className="h-full w-full">
            <Stage environment={spec.environment} picture={view.picture} progress={ctx.progress} />
          </div>
        );
      }}
      renderAside={(ctx) => {
        const view = spec.present(choice, ctx.step, ctx.progress);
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
        const view = spec.present(choice, ctx.step, ctx.progress);
        return (
          <section className="rounded-xl border border-[#E5E7EB] bg-white p-4">
            <h2 className="text-lg font-semibold text-[#111111]">Key takeaways</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-6 text-[#111111]">
              {view.takeaways.map((line) => (
                <li key={line}>{line}</li>
              ))}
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
            <p className="mt-3 text-sm leading-6 text-[#111111]" data-testid="lesson-checkpoint-result">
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

export type { ReactNode };
