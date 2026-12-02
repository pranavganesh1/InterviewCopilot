import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ApiError, type AdminUserDetail, type OnboardingAccess } from "../../lib/api";

const OPTIONS: { value: OnboardingAccess; label: string }[] = [
  { value: "default", label: "Default (follows the global switch)" },
  { value: "allowed", label: "Allowed" },
  { value: "blocked", label: "Blocked" },
];

/** Paid flag and onboarding access for one user. Admin accounts get no controls. */
export default function UserAccessPanel({ detail }: { detail: AdminUserDetail }) {
  const qc = useQueryClient();
  const user = detail.user;
  const patch = useMutation({
    mutationFn: (body: { is_paid?: boolean; onboarding_access?: OnboardingAccess }) =>
      api<AdminUserDetail>(`/admin/users/${user.id}`, {
        method: "PATCH",
        body: JSON.stringify(body),
      }),
    onSuccess: (next) => qc.setQueryData(["admin-user", user.id], next),
  });

  // The backend marks superusers; they cannot be restricted, so nothing is offered.
  if (user.is_admin) {
    return (
      <p data-testid="admin-user-superuser" className="text-xs text-ink-soft">
        Admin account: full access, no restrictions apply.
      </p>
    );
  }
  return (
    <section
      data-testid="user-access-panel"
      className="rounded-lg border border-line bg-surface p-5"
    >
      <h2 className="text-sm font-semibold text-ink-soft">Access</h2>
      <div className="mt-3 flex flex-wrap items-center gap-6">
        <label className="flex items-center gap-2 text-sm text-ink">
          <input
            type="checkbox"
            data-testid="user-paid-switch"
            checked={!!user.is_paid}
            disabled={patch.isPending}
            onChange={(event) => patch.mutate({ is_paid: event.target.checked })}
            className="h-4 w-4 accent-accent"
          />
          Paid (uses the admin keys)
        </label>
        <label className="text-sm text-ink">
          Onboarding access
          <select
            data-testid="user-onboarding-access"
            value={user.onboarding_access ?? "default"}
            disabled={patch.isPending}
            onChange={(event) =>
              patch.mutate({ onboarding_access: event.target.value as OnboardingAccess })
            }
            className="ml-2 rounded-md border border-line bg-surface px-2 py-1.5 text-sm text-ink"
          >
            {OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
      </div>
      {patch.error && (
        <p role="alert" data-testid="user-access-error" className="mt-2 text-xs text-red-600">
          {patch.error instanceof ApiError ? patch.error.message : "Could not update access."}
        </p>
      )}
    </section>
  );
}
