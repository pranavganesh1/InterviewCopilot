import type { components } from "../../lib/api.gen";
import { api } from "../../lib/api";

export type Incident = components["schemas"]["Incident"] & {
  recent_entities?: { [key: string]: string }[];
};

export type IncidentSummary = {
  open: number;
  exhausted: number;
  by_module: Record<string, number>;
};

export function fetchIncidentSummary() {
  return api<IncidentSummary>("/admin/incidents/summary");
}

export function fetchIncidents(filter: { status?: string; module?: string }) {
  const query = new URLSearchParams();
  if (filter.status) query.set("status", filter.status);
  if (filter.module) query.set("module", filter.module);
  const encoded = query.toString();
  const suffix = encoded ? `?${encoded}` : "";
  return api<Incident[]>(`/admin/incidents${suffix}`);
}
