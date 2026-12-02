import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { ApiError } from "../../lib/api/client";
import {
  getAdminOrder,
  getMyOrder,
  saveAdminOrder,
  saveMyOrder,
  startReindex,
  testAdminOrderEntry,
  testMyOrderEntry,
  type AdminOrderView,
  type EmbeddingChoice,
  type OrderEntryTest,
  type UserOrderView,
} from "../../lib/api/providers";
import { moveRow, newRow, toEntries, toRows, type OrderRow } from "./orderRows";
import { isProviderFeatureDisabled } from "./helpers";
import type { ProviderScope } from "./useProviderCredentials";

export type OrderQueryKey = readonly ["my-order"] | readonly ["admin-order"];

export interface RowTest {
  ok: boolean;
  error: string | null;
}

/** Editable model order for one scope. The server view is the source of truth. */
export function useModelOrder(scope: ProviderScope) {
  const qc = useQueryClient();
  const queryKey: OrderQueryKey = scope === "admin" ? ["admin-order"] : ["my-order"];
  const query = useQuery<UserOrderView | AdminOrderView>({
    queryKey,
    queryFn: () => (scope === "admin" ? getAdminOrder() : getMyOrder()),
    retry: false,
  });
  const [rows, setRows] = useState<OrderRow[]>([]);
  const [embedding, setEmbedding] = useState<EmbeddingChoice | null>(null);
  const [tests, setTests] = useState<Record<string, RowTest>>({});
  const [notice, setNotice] = useState<{ kind: "ok" | "error"; text: string } | null>(null);

  // Re-seed the editable draft whenever the server view changes (first load, after a
  // save). Done during render, the documented alternative to a state-setting effect.
  const data = query.data;
  const [seenData, setSeenData] = useState<typeof data>(undefined);
  if (data && data !== seenData) {
    setSeenData(data);
    setRows(toRows(data.entries));
    setTests({});
    if ("embedding" in data) setEmbedding(data.embedding);
  }

  const save = useMutation<UserOrderView | AdminOrderView, Error, void>({
    mutationFn: () =>
      scope === "admin"
        ? saveAdminOrder(toEntries(rows), embedding as EmbeddingChoice)
        : saveMyOrder(toEntries(rows)),
    onSuccess: async (view) => {
      qc.setQueryData(queryKey, view);
      setNotice({ kind: "ok", text: "Model order saved." });
      await qc.invalidateQueries({ queryKey: ["tracks"] });
    },
    onError: (error) =>
      setNotice({
        kind: "error",
        text: error instanceof ApiError ? error.message : "Could not save the model order.",
      }),
  });

  const test = useMutation({
    mutationFn: ({ row }: { row: OrderRow }) => {
      const entry = toEntries([row])[0];
      return scope === "admin" ? testAdminOrderEntry(entry) : testMyOrderEntry(entry);
    },
    onSuccess: (result: OrderEntryTest, { row }) =>
      setTests((prev) => ({ ...prev, [row.key]: { ok: result.ok, error: result.error } })),
    onError: (_error, { row }) =>
      setTests((prev) => ({ ...prev, [row.key]: { ok: false, error: "ConnectionError" } })),
  });

  const reindex = useMutation({
    mutationFn: startReindex,
    onSuccess: () => qc.invalidateQueries({ queryKey }),
  });

  const edit = (key: string, patch: Partial<OrderRow>) =>
    setRows((prev) => prev.map((row) => (row.key === key ? { ...row, ...patch } : row)));

  return {
    scope,
    query,
    view: data,
    featureDisabled: isProviderFeatureDisabled(query.error),
    rows,
    embedding,
    setEmbedding,
    tests,
    notice,
    clearNotice: () => setNotice(null),
    edit,
    add: (row: OrderRow = newRow("gemini")) => setRows((prev) => [...prev, row]),
    remove: (key: string) => setRows((prev) => prev.filter((row) => row.key !== key)),
    move: (index: number, delta: -1 | 1) => setRows((prev) => moveRow(prev, index, delta)),
    save: () => {
      setNotice(null);
      save.mutate();
    },
    saving: save.isPending,
    testRow: (row: OrderRow) => test.mutate({ row }),
    testingKey: test.isPending ? test.variables?.row.key : undefined,
    startReindex: () => reindex.mutate(),
    reindexing: reindex.isPending,
  };
}
