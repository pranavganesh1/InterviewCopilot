import { useRef, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, type VaultItem } from "../../lib/api";
import {
  invalidateVaultQueries,
  MANUAL_CATEGORIES,
  type ManualCategory,
  type ProfileTab,
} from "./constants";
import { buildTabs, createErrorText, groupItems } from "./helpers";

/** State and server mutations behind the profile/vault sidebar. */
export function useVaultSidebar(items: VaultItem[]) {
  const qc = useQueryClient();
  const [tab, setTab] = useState<ProfileTab>("resume");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  const [addCategory, setAddCategory] = useState<ManualCategory>(
    MANUAL_CATEGORIES[0],
  );
  const [addTitle, setAddTitle] = useState("");

  const remove = useMutation({
    mutationFn: (id: string) =>
      api(`/vault/items/${id}`, { method: "DELETE" }),
    onSuccess: () => invalidateVaultQueries(qc),
  });

  const save = useMutation({
    mutationFn: (payload: {
      id: string;
      title: string;
      details?: Record<string, string>;
    }) =>
      api<VaultItem>(`/vault/items/${payload.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          title: payload.title,
          details: payload.details,
        }),
      }),
    onSuccess: () => {
      setEditingId(null);
      invalidateVaultQueries(qc);
    },
  });

  const create = useMutation({
    mutationFn: (payload: { category: ManualCategory; title: string }) =>
      api<{ id: string; category: string; title: string }>("/vault/items", {
        method: "POST",
        body: JSON.stringify({
          category: payload.category,
          title: payload.title,
          details: {},
        }),
      }),
    onSuccess: (created) => {
      setAddTitle("");
      setAdding(false);
      const cat = (created.category || "").toLowerCase();
      if (cat === "skill") setTab("skills");
      else if (cat === "project") setTab("projects");
      else if (cat === "education") setTab("education");
      else if (cat === "internship" || cat === "experience") setTab("experience");
      else if (cat === "achievement") setTab("achievements");
      invalidateVaultQueries(qc);
    },
  });

  // isPending reaches props only after a re-render, so a fast second submit
  // would slip past it. This ref closes that window synchronously.
  const createInFlight = useRef(false);
  const submitCreate = (category: ManualCategory, title: string) => {
    if (createInFlight.current) return;
    createInFlight.current = true;
    create.mutate(
      { category, title },
      {
        onSettled: () => {
          createInFlight.current = false;
        },
      },
    );
  };

  const grouped = groupItems(items);
  const busy = remove.isPending || save.isPending || create.isPending;
  const createError = createErrorText(create.error, create.isError);
  const tabs = buildTabs({
    skills: grouped.skills.length,
    projects: grouped.projects.length,
    education: grouped.education.length,
    experience: grouped.experience.length,
    achievements: grouped.achievements.length,
  });

  return {
    submitCreate,
    tab,
    setTab,
    editingId,
    setEditingId,
    expandedId,
    setExpandedId,
    adding,
    setAdding,
    addCategory,
    setAddCategory,
    addTitle,
    setAddTitle,
    remove,
    save,
    create,
    ...grouped,
    busy,
    createError,
    tabs,
  };
}
