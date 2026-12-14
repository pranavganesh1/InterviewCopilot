import { useCallback, useMemo, useState } from "react";
import { markStudied } from "../../../../catalog/progress";
import { lessonById } from "../../../../registry";
import LearningWorkspace, { type WorkspaceContext } from "../../../../story/LearningWorkspace";
import { sceneForLesson } from "../../../../story/scenes";
import {
  PAGING_EXAMPLE_VA,
  formatHex,
  parseVirtualAddress,
  runPagingLab,
  type PageSizeChoice,
} from "../../../../simulations/paging";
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

  const buildScene = useCallback(
    (ctx: { step: number; progress: number; choice: Record<string, string> }) =>
      sceneForLesson("os-paging", {
        step: ctx.step,
        progress: ctx.progress,
        choice: { ...ctx.choice, faultMode, resident: resident ? "1" : "0" },
      }),
    [faultMode, resident],
  );

  if (!record) return null;

  return (
    <LearningWorkspace
      record={record}
      objective="Follow one C program from the editor to the byte in physical memory."
      steps={PAGING_STEPS}
      testPrefix="paging"
      startPlaying={false}
      objectives={[
        "Virtual address → page + offset",
        "MMU walks the page table",
        "What a page fault costs",
      ]}
      buildScene={buildScene}
      renderAside={(ctx: WorkspaceContext) => {
        const step = PAGING_STEPS[ctx.step];
        return (
          <div className="space-y-3">
            {step.scene === "fault" ? (
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  className={`rounded-md border px-2 py-1 text-xs font-semibold ${faultMode === "missing" ? "border-[#166534] bg-[#F0FDF4]" : "border-[#E5E7EB]"}`}
                  onClick={() => setFaultMode("missing")}
                >
                  Missing page
                </button>
                <button
                  type="button"
                  className={`rounded-md border px-2 py-1 text-xs font-semibold ${faultMode === "forbidden" ? "border-[#166534] bg-[#F0FDF4]" : "border-[#E5E7EB]"}`}
                  onClick={() => setFaultMode("forbidden")}
                >
                  Forbidden
                </button>
              </div>
            ) : null}
            {step.scene === "laboratory" ? (
              <section className="space-y-2 rounded-lg border border-[#E5E7EB] bg-[#FAFAF8] p-3" data-testid="paging-lab">
                <h3 className="text-sm font-semibold text-[#166534]">Paging lab</h3>
                <label className="block text-xs font-semibold">
                  Virtual address
                  <input
                    className="mt-1 w-full rounded-md border border-[#E5E7EB] px-2 py-1 font-mono text-sm"
                    value={addressText}
                    onChange={(e) => setAddressText(e.target.value)}
                    data-testid="paging-address"
                  />
                </label>
                <label className="block text-xs font-semibold">
                  Page size
                  <select
                    className="mt-1 w-full rounded-md border border-[#E5E7EB] px-2 py-1 text-sm"
                    value={pageSize}
                    onChange={(e) => setPageSize(Number(e.target.value) as PageSizeChoice)}
                  >
                    <option value={256}>256</option>
                    <option value={512}>512</option>
                    <option value={1024}>1024</option>
                  </select>
                </label>
                <label className="block text-xs font-semibold">
                  Frame
                  <input
                    type="number"
                    className="mt-1 w-full rounded-md border border-[#E5E7EB] px-2 py-1 text-sm"
                    value={frame}
                    onChange={(e) => setFrame(Number(e.target.value))}
                  />
                </label>
                <label className="flex items-center gap-2 text-xs font-semibold">
                  <input type="checkbox" checked={resident} onChange={(e) => setResident(e.target.checked)} /> Resident
                </label>
                <label className="flex items-center gap-2 text-xs font-semibold">
                  <input type="checkbox" checked={allowed} onChange={(e) => setAllowed(e.target.checked)} /> Allowed
                </label>
                <dl className="space-y-1 text-sm">
                  <div className="flex justify-between">
                    <dt>VPN</dt>
                    <dd className="font-mono font-semibold">{lab.page}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt>Offset</dt>
                    <dd className="font-mono font-semibold">{lab.offset}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt>Physical</dt>
                    <dd className="font-mono font-semibold" data-testid="paging-physical">
                      {lab.kind !== "hit" ? "fault" : formatHex(lab.physical ?? 0)}
                    </dd>
                  </div>
                </dl>
              </section>
            ) : (
              <p className="text-sm text-[#44403C]">Follow the C program into the MMU and physical frames.</p>
            )}
          </div>
        );
      }}
      renderCheckpoint={(ctx: WorkspaceContext) => {
        const step = PAGING_STEPS[ctx.step];
        const checkpoint = step.scene === "fault" ? PAGING_FAULT_CHECKPOINT : PAGING_CHECKPOINT;
        const current = step.scene === "fault" ? faultPicked : picked;
        const setCurrent = step.scene === "fault" ? setFaultPicked : setPicked;
        return (
          <section className="space-y-3 rounded-lg border border-[#E5E7EB] bg-[#FEFCE8] p-3" data-testid="paging-checkpoint">
            <h3 className="text-sm font-semibold">Checkpoint</h3>
            <p className="text-sm leading-6">{checkpoint.prompt}</p>
            <div className="flex flex-col gap-2">
              {checkpoint.options.map((option, index) => (
                <button
                  key={option}
                  type="button"
                  onClick={() => {
                    setCurrent(index);
                    if (index === checkpoint.answer) markStudied("os-paging");
                  }}
                  className={`rounded-md border px-3 py-2 text-left text-sm ${
                    current === index ? "border-[#166534] bg-white" : "border-[#E5E7EB] bg-white"
                  }`}
                >
                  {option}
                </button>
              ))}
            </div>
            {current != null ? (
              <p className="text-sm leading-6">
                {current === checkpoint.answer ? "That matches the lesson. " : "That does not match the lesson. "}
                {checkpoint.explain}
              </p>
            ) : null}
          </section>
        );
      }}
    />
  );
}
