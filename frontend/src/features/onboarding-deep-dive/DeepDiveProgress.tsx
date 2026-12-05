import { useMutation } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { skipDeepDive, type DeepDiveStatus } from "./api";

export function DeepDiveProgress({ status }: { status: DeepDiveStatus }) {
  const navigate = useNavigate();
  const run = status.active_run;
  const skip = useMutation({
    mutationFn: skipDeepDive,
    onSuccess: () => navigate("/"),
  });
  if (!run) return null;
  const index = Math.min(run.progress.done + 1, Math.max(run.progress.total, 1));
  return (
    <div
      data-testid="deep-dive-progress"
      className="flex flex-wrap items-center justify-between gap-2 border-b border-line/70 px-4 py-2"
    >
      <p className="text-sm font-medium text-ink">
        {run.current_item_title?.startsWith("Question ")
          ? `${run.current_item_title} (${index} of ${run.progress.total})`
          : `Project ${index} of ${run.progress.total}: ${run.current_item_title}`}
      </p>
      <div className="flex gap-2">
        <button
          type="button"
          data-testid="deep-dive-finish-later"
          className="text-sm text-ink-soft"
          onClick={() => navigate("/")}
        >
          Finish later
        </button>
        <button
          type="button"
          data-testid="deep-dive-skip"
          className="text-sm text-ink-soft"
          onClick={() => skip.mutate()}
        >
          Skip deep-dive
        </button>
      </div>
    </div>
  );
}
