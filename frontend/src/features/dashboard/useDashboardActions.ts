import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "../../context/AuthContext";
import {
  ApiError,
  api,
  type NextAction,
  type ProfileReview,
  type Track,
} from "../../lib/api";
import {
  COMPANY_MAX,
  JD_MAX,
  SUBJECT_MAX,
  type SortKey,
} from "./helpers";
import type { TrackForm } from "./NewTrackForm";

export type PendingDelete = {
  track: Track;
  attempts: number;
  reports: number;
  returnFocus: HTMLElement | null;
};

export function useDashboardActions() {
  const { refresh } = useAuth();
  const navigate = useNavigate();
  const qc = useQueryClient();

  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState("");
  const [topicFilter, setTopicFilter] = useState("all");
  const [sortKey, setSortKey] = useState<SortKey>("newest");
  const [showDeleted, setShowDeleted] = useState(false);
  const [menuTrackId, setMenuTrackId] = useState<string | null>(null);
  const [startTrack, setStartTrack] = useState<Track | null>(null);
  const [startFocusWeak, setStartFocusWeak] = useState(false);
  const [startDefenseMode, setStartDefenseMode] = useState(false);
  const [pendingDelete, setPendingDelete] = useState<PendingDelete | null>(null);
  const [leavingId, setLeavingId] = useState<string | null>(null);
  const [toast, setToast] = useState<{ id: string; subject: string } | null>(null);
  const [finishError, setFinishError] = useState<string | null>(null);
  const deleteTimerRef = useRef<number | null>(null);
  const [form, setForm] = useState<TrackForm>({
    track_type: "topic",
    subject: "",
    company: "",
    jd_text: "",
  });
  const [touched, setTouched] = useState({ subject: false, company: false, jd: false });

  useEffect(() => {
    return () => {
      if (deleteTimerRef.current !== null) {
        window.clearTimeout(deleteTimerRef.current);
      }
    };
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(null), 6000);
    return () => window.clearTimeout(timer);
  }, [toast]);

  const saveReview = useMutation({
    mutationFn: (body: {
      summary?: string;
      item_statuses?: {
        item_id: string;
        status: "confirmed" | "needs_clarification" | "not_assessed";
        reason?: string;
      }[];
    }) =>
      api<ProfileReview>("/onboarding/review", {
        method: "PATCH",
        body: JSON.stringify(body),
      }),
    onSuccess: (data) => {
      qc.setQueryData(["profile-review"], data);
      void refresh();
    },
  });

  const startRecommended = useMutation({
    mutationFn: (payload?: { subject?: string; track_type?: string }) =>
      api<{ track: Track; created: boolean; review: ProfileReview }>(
        "/onboarding/review/start-recommended",
        { method: "POST", body: JSON.stringify(payload ?? {}) },
      ),
    onSuccess: (data) => {
      qc.setQueryData(["profile-review"], data.review);
      void qc.invalidateQueries({ queryKey: ["tracks"] });
      void refresh();
      navigate(`/tracks/${data.track.id}`);
    },
  });

  const refreshReview = useMutation({
    mutationFn: () =>
      api<ProfileReview>("/onboarding/review/refresh", { method: "POST" }),
    onSuccess: (data) => {
      qc.setQueryData(["profile-review"], data);
      void refresh();
    },
  });

  function handleNextAction(action: NextAction) {
    const kind = action.kind || "recommend_track";
    if (kind === "resume_session" && action.track_id && action.session_id) {
      navigate(`/tracks/${action.track_id}/interview/${action.session_id}`);
      return;
    }
    if (kind === "clarify_profile") {
      navigate("/onboarding");
      return;
    }
    if (kind === "practise_weakness" && action.track_id) {
      navigate(`/tracks/${action.track_id}`);
      return;
    }
    if (
      (kind === "create_track" ||
        kind === "recommend_track" ||
        kind === "practise_weakness") &&
      action.subject
    ) {
      if (action.reuse_existing && action.track_id) {
        navigate(`/tracks/${action.track_id}`);
        return;
      }
      startRecommended.mutate({
        subject: action.subject,
        track_type: action.track_type || "topic",
      });
      return;
    }
    setShowForm(true);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  const finishOpen = useMutation({
    mutationFn: async (row: { session_id: string; track_id: string }) => {
      await api(`/sessions/${row.session_id}/complete`, { method: "POST" });
      return { session_id: row.session_id, track_id: row.track_id };
    },
    onSuccess: (row) => {
      setFinishError(null);
      void qc.invalidateQueries({ queryKey: ["me-open-sessions"] });
      void qc.invalidateQueries({ queryKey: ["me-assessments"] });
      navigate(`/tracks/${row.track_id}/report/${row.session_id}`);
    },
    onError: (err) => {
      setFinishError(
        err instanceof ApiError ? err.message : "Could not finish this interview.",
      );
    },
  });

  const create = useMutation({
    mutationFn: () =>
      api<{ track: Track }>("/tracks", {
        method: "POST",
        body: JSON.stringify({
          track_type: form.track_type,
          subject: form.subject,
          company: form.company || null,
          jd_text: form.track_type === "company_jd" ? form.jd_text : null,
        }),
      }),
    onSuccess: () => {
      setShowForm(false);
      setForm({ track_type: "topic", subject: "", company: "", jd_text: "" });
      setTouched({ subject: false, company: false, jd: false });
      qc.invalidateQueries({ queryKey: ["tracks"] });
    },
  });

  const restore = useMutation({
    mutationFn: (id: string) => api(`/tracks/${id}/restore`, { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["tracks"] });
      qc.invalidateQueries({ queryKey: ["me-assessments"] });
      qc.invalidateQueries({ queryKey: ["me-open-sessions"] });
    },
  });

  const reauthor = useMutation({
    mutationFn: (id: string) => api(`/tracks/${id}/reauthor-brief`, { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["tracks"] });
    },
  });

  const subjectError =
    form.subject.length > SUBJECT_MAX
      ? `Use ${SUBJECT_MAX} characters or fewer.`
      : touched.subject && !form.subject.trim()
        ? form.track_type === "role" || form.track_type === "company_jd"
          ? "Enter a role."
          : "Enter a subject."
        : "";
  const companyError =
    form.company.length > COMPANY_MAX ? `Use ${COMPANY_MAX} characters or fewer.` : "";
  const jdError =
    form.jd_text.length > JD_MAX
      ? "Job description must be 20,000 characters or fewer."
      : touched.jd && form.track_type === "company_jd" && !form.jd_text.trim()
        ? "Paste a job description."
        : "";
  const formReady =
    form.subject.trim().length > 0 &&
    form.subject.length <= SUBJECT_MAX &&
    form.company.length <= COMPANY_MAX &&
    (form.track_type !== "company_jd" ||
      (form.jd_text.trim().length > 0 && form.jd_text.length <= JD_MAX));

  function closeDeleteDialog() {
    const focus = pendingDelete?.returnFocus;
    setPendingDelete(null);
    focus?.focus();
  }

  function onTrackDeleted(track: Track) {
    setPendingDelete(null);
    setLeavingId(track.id);
    const wait = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 160;
    if (deleteTimerRef.current !== null) {
      window.clearTimeout(deleteTimerRef.current);
    }
    deleteTimerRef.current = window.setTimeout(() => {
      deleteTimerRef.current = null;
      setLeavingId(null);
      qc.setQueryData<Track[]>(["tracks", showDeleted], (current) =>
        (current ?? []).filter((item) => item.id !== track.id),
      );
      void qc.invalidateQueries({ queryKey: ["tracks"] });
      void qc.invalidateQueries({ queryKey: ["me-assessments"] });
      void qc.invalidateQueries({ queryKey: ["me-open-sessions"] });
      setToast({ id: track.id, subject: track.subject });
    }, wait);
  }

  async function undoDelete() {
    if (!toast) return;
    const target = toast;
    setToast(null);
    await restore.mutateAsync(target.id);
  }

  const reviewBusy =
    saveReview.isPending || startRecommended.isPending || refreshReview.isPending;
  const refreshReviewError = (() => {
    if (!refreshReview.isError) return null;
    if (refreshReview.error instanceof ApiError) {
      if (refreshReview.error.status === 429) {
        return (
          refreshReview.error.message ||
          "Please wait a moment before refreshing again."
        );
      }
      if (refreshReview.error.status === 503) {
        return (
          refreshReview.error.message ||
          "The model is busy right now — retry in a minute."
        );
      }
      return refreshReview.error.message;
    }
    if (refreshReview.error instanceof Error) {
      return refreshReview.error.message;
    }
    return "Could not refresh your preparation plan.";
  })();

  return {
    showForm,
    setShowForm,
    search,
    setSearch,
    topicFilter,
    setTopicFilter,
    sortKey,
    setSortKey,
    showDeleted,
    setShowDeleted,
    menuTrackId,
    setMenuTrackId,
    startTrack,
    setStartTrack,
    startFocusWeak,
    setStartFocusWeak,
    startDefenseMode,
    setStartDefenseMode,
    pendingDelete,
    setPendingDelete,
    leavingId,
    toast,
    finishError,
    setFinishError,
    form,
    setForm,
    touched,
    setTouched,
    subjectError,
    companyError,
    jdError,
    formReady,
    saveReview,
    startRecommended,
    refreshReview,
    finishOpen,
    create,
    restore,
    reauthor,
    handleNextAction,
    closeDeleteDialog,
    onTrackDeleted,
    undoDelete,
    reviewBusy,
    refreshReviewError,
  };
}
