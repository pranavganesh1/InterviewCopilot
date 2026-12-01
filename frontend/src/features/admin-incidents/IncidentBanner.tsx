import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { fetchIncidentSummary } from "./api";

export default function IncidentBanner() {
  const summary = useQuery({
    queryKey: ["admin-incidents-summary"],
    queryFn: fetchIncidentSummary,
    refetchInterval: 60_000,
  });
  const open = summary.data?.open ?? 0;
  const exhausted = summary.data?.exhausted ?? 0;
  if (open + exhausted === 0) return null;
  const severe = exhausted > 0;
  return (
    <Link
      to="/admin/incidents"
      data-testid="incident-banner"
      className={`block rounded-lg border px-4 py-3 text-sm ${
        severe
          ? "border-red-300 bg-red-50 text-red-900"
          : "border-amber-300 bg-amber-50 text-amber-950"
      }`}
    >
      {open} open, {exhausted} exhausted incidents
    </Link>
  );
}
