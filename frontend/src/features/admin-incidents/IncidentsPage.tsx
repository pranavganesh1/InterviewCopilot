import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { fetchIncidents, type Incident } from "./api";
import IncidentBanner from "./IncidentBanner";

function entityText(row: Incident) {
  const recent = row.recent_entities ?? [];
  if (recent.length === 0) {
    return Object.entries(row.entity_ids ?? {})
      .map(([key, value]) => `${key}:${value}`)
      .join(", ");
  }
  return recent
    .map((entity) =>
      Object.entries(entity)
        .map(([key, value]) => `${key}:${value}`)
        .join(", "),
    )
    .join(" · ");
}

export default function IncidentsPage() {
  const [status, setStatus] = useState("");
  const [module, setModule] = useState("");
  const incidents = useQuery({
    queryKey: ["admin-incidents", status, module],
    queryFn: () =>
      fetchIncidents({
        status: status || undefined,
        module: module || undefined,
      }),
  });

  return (
    <div className="space-y-6">
      <IncidentBanner />
      <div>
        <h1 className="text-xl font-semibold">Admin · Incidents</h1>
        <p className="text-sm text-stone-500">
          Open and exhausted failures. This view is read-only.
        </p>
      </div>
      <div className="flex flex-wrap gap-3">
        <label className="text-sm text-stone-600">
          Status
          <select
            className="ml-2 rounded-md border border-stone-200 bg-surface px-2 py-1"
            data-testid="incident-status-filter"
            value={status}
            onChange={(event) => setStatus(event.target.value)}
          >
            <option value="">All</option>
            <option value="open">open</option>
            <option value="exhausted">exhausted</option>
            <option value="auto_resolved">auto_resolved</option>
          </select>
        </label>
        <label className="text-sm text-stone-600">
          Module
          <input
            className="ml-2 rounded-md border border-stone-200 bg-surface px-2 py-1"
            data-testid="incident-module-filter"
            value={module}
            onChange={(event) => setModule(event.target.value)}
          />
        </label>
      </div>
      {incidents.isLoading ? (
        <p className="text-stone-500">Loading incidents…</p>
      ) : incidents.error instanceof Error ? (
        <p className="text-red-600">{incidents.error.message}</p>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-stone-200 bg-surface">
          <table className="w-full text-sm" data-testid="incidents-table">
            <thead>
              <tr className="border-b border-stone-200 text-left text-xs text-stone-400">
                <th className="px-4 py-2.5">Module</th>
                <th>Phase</th>
                <th>Cause</th>
                <th>Count</th>
                <th>First seen</th>
                <th>Last seen</th>
                <th>Status</th>
                <th>Sample error</th>
                <th>Entities</th>
              </tr>
            </thead>
            <tbody>
              {(incidents.data ?? []).map((row) => (
                <tr key={row.id} className="border-t border-stone-100">
                  <td className="px-4 py-2">{row.module}</td>
                  <td>{row.phase}</td>
                  <td>{row.cause}</td>
                  <td>{row.count}</td>
                  <td>{row.first_seen}</td>
                  <td>{row.last_seen}</td>
                  <td>{row.status}</td>
                  <td>{row.sample_error}</td>
                  <td>{entityText(row)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
