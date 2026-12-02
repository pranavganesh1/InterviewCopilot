import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getLlmSettings, saveLlmSettings } from "../../lib/api/providers";

/** Admin switch: let users without a key try onboarding on the admin keys. */
export default function FreeOnboardingSwitch() {
  const qc = useQueryClient();
  const settings = useQuery({ queryKey: ["admin-llm-settings"], queryFn: getLlmSettings });
  const save = useMutation({
    mutationFn: saveLlmSettings,
    onSuccess: (data) => qc.setQueryData(["admin-llm-settings"], data),
  });
  if (!settings.data) return null;
  return (
    <label className="flex items-center gap-2 text-sm text-ink">
      <input
        type="checkbox"
        data-testid="free-onboarding-switch"
        checked={settings.data.free_onboarding_enabled}
        disabled={save.isPending}
        onChange={(event) => save.mutate({ free_onboarding_enabled: event.target.checked })}
        className="h-4 w-4 accent-accent"
      />
      Free onboarding on admin keys
    </label>
  );
}
