import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { dismissDeepDivePrompt, fetchDeepDiveStatus, startDeepDive } from "./api";

export function DeepDivePrompt() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const status = useQuery({
    queryKey: ["deep-dive-status"],
    queryFn: fetchDeepDiveStatus,
  });
  const start = useMutation({
    mutationFn: startDeepDive,
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["deep-dive-status"] }),
        queryClient.invalidateQueries({ queryKey: ["onboarding-state"] }),
      ]);
      navigate("/onboarding");
    },
  });
  const dismiss = useMutation({
    mutationFn: dismissDeepDivePrompt,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["deep-dive-status"] }),
  });

  const data = status.data;
  if (!data || (data.prompt !== "show" && !data.active_run)) return null;
  const continuing = Boolean(data.active_run);
  return (
    <section
      data-testid="deep-dive-prompt"
      className="rounded-lg border border-stone-200 bg-surface p-5"
    >
      <h2 className="text-base font-semibold text-stone-900">Tell us more about your work</h2>
      <p className="mt-1 text-sm text-stone-500">
        Your resume shows what you did. A few quick questions about how you did it make
        your mock interviews much more personal. Takes about 5 minutes.
      </p>
      <div className="mt-3 flex gap-2">
        <button
          type="button"
          data-testid="deep-dive-start"
          className="rounded-md bg-stone-900 px-3 py-1.5 text-sm text-white dark:text-page"
          onClick={() => start.mutate()}
          disabled={start.isPending}
        >
          {start.isPending ? "Opening…" : continuing ? "Continue" : "Start"}
        </button>
        <button
          type="button"
          data-testid="deep-dive-dismiss"
          className="rounded-md border border-stone-200 px-3 py-1.5 text-sm"
          onClick={() => dismiss.mutate()}
        >
          Not now
        </button>
      </div>
      {start.isError && (
        <p role="alert" className="mt-2 text-sm text-danger">
          Couldn’t open Deep Dive. Try again.
        </p>
      )}
    </section>
  );
}
