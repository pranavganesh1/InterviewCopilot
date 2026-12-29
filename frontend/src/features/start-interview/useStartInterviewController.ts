import { isLlmNotConfigured } from "../../components/llmNotConfigured";
import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import {
  api,
  type AssessmentFocus,
  type Progression,
  type TrackWeaknesses,
  type VaultItem,
} from "../../lib/api";
import {
  PERSONA_OPTIONS,
  readStoredPersonaId,
  storePersonaId,
  type PersonaId,
} from "../../lib/personas";
import {
  friendly,
  focusable,
  type Mode,
  type OpenSessionPayload,
  type Phase,
  type StartTrack,
} from "./helpers";

interface Args {
  assessment?: AssessmentFocus;
  track: StartTrack | null;
  onClose: () => void;
  initialFocusWeak: boolean;
  initialUseResume: boolean;
  initialDefenseMode: boolean;
  claimSeeds: { vault_item_id?: string; claim: string; excerpt?: string; title?: string }[];
}

export function useStartInterviewController({
  track,
  onClose,
  initialFocusWeak,
  initialUseResume,
  initialDefenseMode,
  claimSeeds,
  assessment,
}: Args) {
  const navigate = useNavigate();
  const panelRef = useRef<HTMLDivElement>(null);
  const returnTo = useRef<HTMLElement | null>(null);
  const seenTrack = useRef<string | null>(null);
  const onCloseRef = useRef(onClose);
  const [choice, setChoice] = useState<{ trackId: string; phase: Phase } | null>(null);
  const [mode, setMode] = useState<Mode>("strict");
  const [duration, setDuration] = useState(60);
  const [custom, setCustom] = useState("");
  const [useCustom, setUseCustom] = useState(false);
  const [useResume, setUseResume] = useState(false);
  const [defenseMode, setDefenseMode] = useState(initialDefenseMode);
  const [focusWeak, setFocusWeak] = useState(initialFocusWeak);
  const [personaId, setPersonaId] = useState<PersonaId>(() => readStoredPersonaId());
  const [error, setError] = useState<string | null>(null);
  // The backend says no model is configured: the modal links to Profile instead of retrying.
  const [errorNeedsKey, setErrorNeedsKey] = useState(false);
  const failWith = (err: unknown) => {
    setError(friendly(err));
    setErrorNeedsKey(isLlmNotConfigured(err));
  };
  const [retry, setRetry] = useState<"start" | "finish" | null>(null);
  const [finishing, setFinishing] = useState(false);
  const [finishId, setFinishId] = useState<string | null>(null);
  const [olderOpen, setOlderOpen] = useState(false);
  const [starting, setStarting] = useState(false);
  const startLock = useRef(false);

  const openSession = useQuery({
    queryKey: ["open-session", track?.id],
    enabled: Boolean(track),
    retry: false,
    queryFn: () => api<OpenSessionPayload>(`/tracks/${track!.id}/open-session`),
  });
  const progression = useQuery({
    queryKey: ["progression", track?.id],
    enabled: Boolean(track),
    retry: false,
    queryFn: () => api<Progression>(`/tracks/${track!.id}/progression`),
  });
  const vault = useQuery({
    queryKey: ["vault-items"],
    enabled: Boolean(track),
    retry: false,
    queryFn: () => api<VaultItem[]>("/vault/items"),
  });
  const weaknesses = useQuery({
    queryKey: ["weaknesses", track?.id],
    enabled: Boolean(track),
    retry: false,
    queryFn: () => api<TrackWeaknesses>(`/tracks/${track!.id}/weaknesses`),
  });

  const isBriefAuthoring = track?.brief_status === "authoring";

  const openSessions =
    openSession.data?.sessions ??
    (openSession.data?.session ? [openSession.data.session] : []);
  const unfinished = openSessions[0] ?? openSession.data?.session ?? null;
  const olderSessions = openSessions.slice(1);
  const emptyCount = openSessions.filter((row) => row.answered_count === 0).length;
  const guidedAvailable = Boolean(progression.data?.guided_available);
  const strictCompleted = progression.data?.strict_completed ?? 0;
  const vaultReady = (vault.data ?? []).some((item) =>
    ["project", "skill", "internship"].includes((item.category || "").toLowerCase()),
  );
  const projectReady = (vault.data ?? []).some(
    (item) => (item.category || "").toLowerCase() === "project",
  );
  const weakReady = Boolean(weaknesses.data?.has_data && (weaknesses.data.weak?.length ?? 0) > 0);

  // Reset per-track UI state with the render-time adjustment pattern.
  const [resetKey, setResetKey] = useState<string | null>(null);
  const [modeInitKey, setModeInitKey] = useState<string | null>(null);
  const currentResetKey = track ? `${track.id}:${String(initialDefenseMode)}` : null;
  if (resetKey !== currentResetKey) {
    setResetKey(currentResetKey);
    setOlderOpen(false);
    setFinishId(null);
    setMode("strict");
    setModeInitKey(null);
    // Render-time adjustment pattern: the lock must be released in the same
    // commit as the state resets above. Moving this to an effect would leave a
    // window where the UI looks ready but requests are still blocked.
    // oxlint-disable-next-line react/refs
    startLock.current = false;
    setStarting(false);
    setDefenseMode(initialDefenseMode);
  }

  // Pre-select Guided once the backend says it is available for this track/user.
  if (track && progression.isSuccess && !progression.isFetching && modeInitKey !== track.id) {
    setModeInitKey(track.id);
    setMode(!assessment && progression.data?.guided_available ? "guided" : "strict");
  }

  // Apply one-shot defaults once the vault/weakness data is available.
  const [vaultInitKey, setVaultInitKey] = useState<string | null>(null);
  if (track && vault.isSuccess && vaultInitKey !== track.id) {
    setVaultInitKey(track.id);
    setUseResume(
      initialUseResume || initialDefenseMode || vaultReady || claimSeeds.length > 0,
    );
    if (initialDefenseMode && projectReady) setDefenseMode(true);
  }
  const [weakInitKey, setWeakInitKey] = useState<string | null>(null);
  const currentWeakKey = `${track?.id ?? ""}:${weakReady}`;
  if (initialFocusWeak && weakReady && weakInitKey !== currentWeakKey) {
    setWeakInitKey(currentWeakKey);
    setFocusWeak(true);
  }

  const phase: Phase =
    choice && track && choice.trackId === track.id
      ? choice.phase
      : !track || openSession.isLoading
        ? "loading"
        : unfinished
          ? "resume"
          : "setup";
  const customValue = parseInt(custom, 10);
  const customValid = !Number.isNaN(customValue) && customValue >= 15 && customValue <= 240;
  const startMinutes = useCustom ? (customValid ? customValue : null) : duration;

  const start = useMutation({
    mutationFn: async () => {
      if (!track || startMinutes == null) throw new Error("Choose a duration first.");
      if (unfinished) {
        if ((unfinished.answered_count ?? 0) === 0) {
          await api(`/sessions/${unfinished.id}/abort`, { method: "POST" });
        } else {
          await api(`/sessions/${unfinished.id}/complete`, { method: "POST" });
        }
      }
      storePersonaId(personaId);
      const defend = Boolean(defenseMode && projectReady);
      return api<{ session: { id: string } }>(`/tracks/${track.id}/sessions`, {
        method: "POST",
        body: JSON.stringify({
          mode,
          assessment,
          duration_minutes: startMinutes,
          use_resume: useResume || defend,
          include_vault_topics: useResume || defend,
          focus_weak: focusWeak,
          defense_mode: defend,
          persona_id: personaId,
          claim_seeds: useResume || defend ? claimSeeds.slice(0, 24) : [],
        }),
      });
    },
    onSuccess: (data) => {
      if (!track) return;
      navigate(`/tracks/${track.id}/interview/${data.session.id}`);
    },
    onError: (err) => {
      setRetry("start");
      failWith(err);
    },
    onSettled: () => {
      startLock.current = false;
      setStarting(false);
    },
  });

  const closeEmpty = useMutation({
    mutationFn: async () => {
      if (!track) throw new Error("No track selected.");
      return api<{ closed_count: number; session_ids: string[] }>(
        `/tracks/${track.id}/close-empty-sessions`,
        { method: "POST" },
      );
    },
    onSuccess: async () => {
      setChoice(null);
      setOlderOpen(false);
      await openSession.refetch();
    },
    onError: (err) => {
      failWith(err);
    },
  });

  const requestBusy = finishing || start.isPending || starting || closeEmpty.isPending;

  useEffect(() => {
    onCloseRef.current = onClose;
    if (!track) {
      seenTrack.current = null;
      return;
    }
    const root = panelRef.current;
    if (!root) return;
    if (seenTrack.current !== track.id) {
      seenTrack.current = track.id;
      setFocusWeak(initialFocusWeak);
      setPersonaId(readStoredPersonaId());
      returnTo.current =
        document.activeElement instanceof HTMLElement ? document.activeElement : null;
    }
    const items = focusable(root);
    const preferred = root.querySelector<HTMLElement>("[data-autofocus]");
    (preferred && !preferred.hasAttribute("disabled") ? preferred : items[0])?.focus();

    function dismiss() {
      onCloseRef.current();
      returnTo.current?.focus();
    }
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        dismiss();
        return;
      }
      if (event.key !== "Tab" || !root) return;
      const list = focusable(root);
      if (list.length === 0) return;
      const first = list[0];
      const last = list[list.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [track, phase, requestBusy, onClose, initialFocusWeak]);

  function choose(next: Phase) {
    setError(null);
    setChoice({ trackId: track!.id, phase: next });
  }

  function close() {
    onClose();
    returnTo.current?.focus();
  }

  async function finish(sessionId?: string) {
    const id = sessionId ?? finishId ?? unfinished?.id;
    if (!id) return;
    setFinishing(true);
    setError(null);
    try {
      await api(`/sessions/${id}/complete`, { method: "POST" });
      navigate(`/tracks/${track!.id}/report/${id}`);
    } catch (err) {
      setRetry("finish");
      failWith(err);
    } finally {
      setFinishing(false);
    }
  }

  function tryAgain() {
    if (retry === "finish") void finish();
    else {
      if (startLock.current) return;
      startLock.current = true;
      setStarting(true);
      start.mutate();
    }
  }

  function requestStart() {
    if (requestBusy || startMinutes == null || startLock.current) return;
    startLock.current = true;
    setStarting(true);
    setError(null);
    start.mutate();
  }

  return {
    panelRef,
    phase,
    mode,
    setMode,
    duration,
    setDuration,
    custom,
    setCustom,
    useCustom,
    setUseCustom,
    useResume,
    setUseResume,
    defenseMode,
    setDefenseMode,
    focusWeak,
    setFocusWeak,
    personaId,
    setPersonaId,
    error,
    errorNeedsKey,
    retry,
    setFinishId,
    olderOpen,
    setOlderOpen,
    starting,
    start,
    closeEmpty,
    finish,
    requestBusy,
    isBriefAuthoring,
    guidedAvailable,
    strictCompleted,
    openSessions,
    openSessionsLoading: openSession.isLoading,
    navigateToSession: (id: string) => navigate(`/tracks/${track?.id}/interview/${id}`),
    unfinished,
    olderSessions,
    emptyCount,
    vaultReady,
    projectReady,
    weakReady,
    startMinutes,
    choose,
    close,
    tryAgain,
    requestStart,
    PERSONA_OPTIONS,
  };
}
