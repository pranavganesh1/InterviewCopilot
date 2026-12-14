import { useMemo, useState } from "react";
import { markStudied } from "../../../../catalog/progress";
import JourneyPlayer, { journeyControlClass } from "../../../../engine/JourneyPlayer";
import { lessonById } from "../../../../registry";
import {
  PAGING_EXAMPLE_VA,
  formatHex,
  parseVirtualAddress,
  runPagingLab,
  type PageSizeChoice,
} from "../../../../simulations/paging";
import PagingJourney from "./PagingJourney";
import { PAGING_CHECKPOINT, PAGING_FAULT_CHECKPOINT, PAGING_STEPS } from "./lesson";

export default function PagingLesson() {
  const record = lessonById("os-paging");
  const [addressText, setAddressText] = useState("0x0325");
  const [pageSize, setPageSize] = useState<PageSizeChoice>(256);
  const [frame, setFrame] = useState(7);
  const [resident, setResident] = useState(true);
  const [allowed, setAllowed] = useState(true);
  const [faultMode, setFaultMode] = useState<"missing" | "forbidden">("missing");
  const [picked, setPicked] = useState<number | null>(null);
  const [faultPicked, setFaultPicked] = useState<number | null>(null);
  const parsed = parseVirtualAddress(addressText);
  const lab = useMemo(
    () =>
      runPagingLab({
        virtualAddress: parsed ?? PAGING_EXAMPLE_VA,
        pageSize,
        frame,
        resident,
        allowed,
      }),
    [parsed, pageSize, frame, resident, allowed],
  );

  if (!record) return null;

  function choose(index: number) {
    setPicked(index);
    if (index === PAGING_CHECKPOINT.answer) markStudied("os-paging");
  }

  function resetLab() {
    setAddressText("0x0325");
    setPageSize(256);
    setFrame(7);
    setResident(true);
    setAllowed(true);
  }

  return (
    <JourneyPlayer
      record={record}
      objective="Follow one C program from the editor to the byte in physical memory."
      steps={PAGING_STEPS}
      testPrefix="paging"
      startPlaying={false}
      renderStage={(ctx) => {
        const step = PAGING_STEPS[ctx.step];
        const shown =
          step.scene === "laboratory"
            ? lab
            : runPagingLab({
                virtualAddress: PAGING_EXAMPLE_VA,
                pageSize: 256,
                frame: 7,
                resident: faultMode === "missing" && step.scene === "fault" ? false : true,
                allowed: faultMode === "forbidden" && step.scene === "fault" ? false : true,
              });
        return (
          <PagingJourney scene={step.scene} progress={ctx.progress} faultMode={faultMode} lab={shown} />
        );
      }}
      renderArticleExtras={(ctx) => {
        const step = PAGING_STEPS[ctx.step];
        if (step.scene !== "fault") return null;
        return (
          <div className="flex flex-wrap gap-2">
            <button type="button" className={journeyControlClass} onClick={() => setFaultMode("missing")}>
              Not resident
            </button>
            <button type="button" className={journeyControlClass} onClick={() => setFaultMode("forbidden")}>
              Not allowed
            </button>
          </div>
        );
      }}
      renderAside={(ctx) => {
        const step = PAGING_STEPS[ctx.step];
        const revealPhysical =
          step.scene === "physical" || step.scene === "laboratory" || step.scene === "check";
        const shown =
          step.scene === "laboratory"
            ? lab
            : runPagingLab({
                virtualAddress: PAGING_EXAMPLE_VA,
                pageSize: 256,
                frame: 7,
                resident: faultMode === "missing" && step.scene === "fault" ? false : true,
                allowed: faultMode === "forbidden" && step.scene === "fault" ? false : true,
              });
        return (
          <section className="rounded-xl border border-[#E5E7EB] bg-white p-4">
            <h2 className="text-lg font-semibold text-[#166534]">Interactive simulation</h2>
            {step.scene === "laboratory" ? (
              <LabForm
                addressText={addressText}
                pageSize={pageSize}
                frame={frame}
                resident={resident}
                allowed={allowed}
                parsed={parsed}
                onAddress={setAddressText}
                onPageSize={setPageSize}
                onFrame={setFrame}
                onResident={setResident}
                onAllowed={setAllowed}
                onReset={resetLab}
              />
            ) : (
              <p className="mt-2 text-sm leading-6 text-[#44403c]">
                The story keeps the teaching example fixed. Open the experiment step to change the address, page
                size, frame, residency, and permission.
              </p>
            )}
            <dl className="mt-4 space-y-2 text-sm text-[#111111]" data-testid="paging-fault">
              <ResultRow
                label="Page"
                value={
                  revealPhysical ||
                  step.scene === "lookup" ||
                  step.scene === "fault" ||
                  step.scene === "laboratory"
                    ? formatHex(shown.page, 2)
                    : "—"
                }
                testId="paging-page"
              />
              <ResultRow
                label="Offset"
                value={
                  revealPhysical ||
                  step.scene === "lookup" ||
                  step.scene === "fault" ||
                  step.scene === "laboratory"
                    ? String(shown.offset)
                    : "—"
                }
                testId="paging-offset-readout"
              />
              <ResultRow
                label="Frame"
                value={
                  shown.kind === "hit" &&
                  (revealPhysical || step.scene === "lookup" || step.scene === "laboratory")
                    ? String(shown.frame)
                    : "—"
                }
              />
              <ResultRow
                label="Physical"
                value={physicalText(revealPhysical, step.scene, shown.kind, shown.physical)}
                testId="paging-physical"
              />
            </dl>
            {(revealPhysical || step.scene === "fault" || step.scene === "laboratory") && (
              <p className="mt-3 text-sm leading-6 text-[#111111]">{shown.reason}</p>
            )}
          </section>
        );
      }}
      takeaways={(ctx) => (
        <section className="rounded-xl border border-[#E5E7EB] bg-white p-4">
          <h2 className="text-lg font-semibold text-[#111111]">Key takeaways</h2>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-6 text-[#111111]">
            <li>The processor runs machine instructions, not C source.</li>
            <li>A process gets a virtual address space. The file is not all loaded at once.</li>
            {ctx.step >= 8 && <li>0x0325 in this lesson is page 3, offset 37, frame 7, physical 1829.</li>}
            {ctx.step >= 9 && <li>A not-resident page can be loaded. A forbidden access is not a disk read.</li>}
          </ul>
        </section>
      )}
      renderCheckpoint={(ctx) => {
        if (PAGING_STEPS[ctx.step].scene !== "check") return null;
        return (
          <section
            className="space-y-6 rounded-xl border border-[#E5E7EB] bg-[#FEFCE8] p-5"
            data-testid="paging-checkpoint"
          >
            <Question
              prompt={PAGING_CHECKPOINT.prompt}
              options={PAGING_CHECKPOINT.options}
              picked={picked}
              answer={PAGING_CHECKPOINT.answer}
              explain={PAGING_CHECKPOINT.explain}
              onPick={choose}
              resultId="paging-checkpoint-result"
            />
            <Question
              prompt={PAGING_FAULT_CHECKPOINT.prompt}
              options={PAGING_FAULT_CHECKPOINT.options}
              picked={faultPicked}
              answer={PAGING_FAULT_CHECKPOINT.answer}
              explain={PAGING_FAULT_CHECKPOINT.explain}
              onPick={setFaultPicked}
            />
            <p className="text-sm text-[#44403c]">These checks are study practice. They are not interview results.</p>
          </section>
        );
      }}
    />
  );
}

function physicalText(reveal: boolean, scene: string, kind: string, physical: number | null) {
  if (scene === "fault" && kind !== "hit") return kind === "forbidden" ? "forbidden" : "not resident";
  if ((reveal || scene === "laboratory") && physical != null) return formatHex(physical);
  return "—";
}

function ResultRow({ label, value, testId }: { label: string; value: string; testId?: string }) {
  return (
    <div className="flex justify-between gap-3 rounded-md border border-[#E5E7EB] px-3 py-2" data-testid={testId}>
      <dt className="text-[#78716c]">{label}</dt>
      <dd className="font-semibold">{value}</dd>
    </div>
  );
}

function LabForm({
  addressText,
  pageSize,
  frame,
  resident,
  allowed,
  parsed,
  onAddress,
  onPageSize,
  onFrame,
  onResident,
  onAllowed,
  onReset,
}: {
  addressText: string;
  pageSize: PageSizeChoice;
  frame: number;
  resident: boolean;
  allowed: boolean;
  parsed: number | null;
  onAddress: (value: string) => void;
  onPageSize: (value: PageSizeChoice) => void;
  onFrame: (value: number) => void;
  onResident: (value: boolean) => void;
  onAllowed: (value: boolean) => void;
  onReset: () => void;
}) {
  return (
    <div className="mt-3 space-y-3" data-testid="paging-laboratory">
      <label className="block text-sm font-semibold text-[#111111]" htmlFor="paging-va">
        Virtual address
        <input
          id="paging-va"
          data-testid="paging-va"
          value={addressText}
          onChange={(event) => onAddress(event.target.value)}
          className="mt-1 w-full rounded-md border border-[#E5E7EB] px-3 py-2 font-mono text-sm"
        />
      </label>
      <label className="block text-sm font-semibold text-[#111111]" htmlFor="paging-bits">
        Page size
        <select
          id="paging-bits"
          data-testid="paging-bits"
          value={pageSize}
          onChange={(event) => onPageSize(Number(event.target.value) as PageSizeChoice)}
          className="mt-1 w-full rounded-md border border-[#E5E7EB] bg-white px-3 py-2 text-sm"
        >
          <option value={256}>256 bytes</option>
          <option value={1024}>1024 bytes</option>
          <option value={4096}>4096 bytes · 4 KiB</option>
        </select>
      </label>
      <label className="block text-sm font-semibold text-[#111111]" htmlFor="paging-frame">
        Frame for this page (0–15)
        <input
          id="paging-frame"
          type="number"
          min={0}
          max={15}
          value={frame}
          onChange={(event) => onFrame(Number(event.target.value))}
          className="mt-1 w-full rounded-md border border-[#E5E7EB] px-3 py-2 text-sm"
        />
      </label>
      <label className="flex items-center gap-2 text-sm text-[#111111]">
        <input type="checkbox" checked={resident} onChange={(event) => onResident(event.target.checked)} />
        Page is resident in RAM
      </label>
      <label className="flex items-center gap-2 text-sm text-[#111111]">
        <input type="checkbox" checked={allowed} onChange={(event) => onAllowed(event.target.checked)} />
        Access is allowed
      </label>
      <div className="flex gap-2">
        <button
          type="button"
          className="rounded-md bg-[#166534] px-3 py-2 text-sm font-semibold text-white"
          onClick={() => onAddress(addressText)}
        >
          Translate
        </button>
        <button type="button" className={journeyControlClass} onClick={onReset}>
          Reset
        </button>
      </div>
      {parsed == null && <p className="text-sm text-[#44403c]">Enter a hex address from 0x0000 to 0xFFFF.</p>}
    </div>
  );
}

function Question({
  prompt,
  options,
  picked,
  answer,
  explain,
  onPick,
  resultId,
}: {
  prompt: string;
  options: string[];
  picked: number | null;
  answer: number;
  explain: string;
  onPick: (index: number) => void;
  resultId?: string;
}) {
  return (
    <div>
      <p className="text-base font-medium leading-7 text-[#111111]">{prompt}</p>
      <div className="mt-3 flex flex-col gap-2">
        {options.map((option, index) => (
          <button
            key={option}
            type="button"
            onClick={() => onPick(index)}
            className={`rounded-md border px-3 py-2 text-left text-sm ${
              picked === index ? "border-[#166534] bg-white" : "border-[#E5E7EB] bg-white"
            }`}
          >
            {option}
          </button>
        ))}
      </div>
      {picked != null && (
        <p className="mt-3 text-sm leading-6 text-[#111111]" data-testid={resultId}>
          {picked === answer ? "That matches the lesson. " : "That does not match the lesson. "}
          {explain}
        </p>
      )}
    </div>
  );
}
