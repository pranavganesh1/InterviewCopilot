import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../../context/AuthContext";
import {
  ApiError,
  api,
  type AssessmentSummary,
  type CareerEvidenceBasis,
  type CareerIntelligence,
  type OpenSessionRow,
  type ProfileReview,
  type RoadmapCompletion,
  type Track,
  type TrackWeaknesses,
} from "../../lib/api";
import { scoreDelta } from "./helpers";
import type { ChartPoint, DashboardRoadmapStep } from "./CareerAnalysis";
import type { NextAction } from "../../lib/api";

interface Filters {
  showDeleted: boolean;
  search: string;
  topicFilter: string;
  sortKey: "newest" | "oldest" | "highest_score";
}

function formatEvidenceBasis(basis: CareerEvidenceBasis | string | undefined): string {
  if (!basis) return "";
  if (typeof basis === "string") return basis;
  return [basis.kind, basis.source, basis.project]
    .filter((part): part is string => typeof part === "string" && Boolean(part))
    .map((part) => part.replaceAll("_", " "))
    .join(" · ");
}

export function useDashboardQueries({
  showDeleted,
  search,
  topicFilter,
  sortKey,
}: Filters) {
  const { user } = useAuth();
  // The "this week" window advances on a timer instead of calling Date.now()
  // during render, which keeps the component pure.
  const [nowMs, setNowMs] = useState(() => Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNowMs(Date.now()), 60_000);
    return () => window.clearInterval(timer);
  }, []);

  const tracks = useQuery({
    queryKey: ["tracks", showDeleted],
    queryFn: () =>
      api<Track[]>(showDeleted ? "/tracks?include_archived=true" : "/tracks"),
    refetchInterval: (query) => {
      const hasAuthoring = query.state.data?.some(
        (t) => t.brief_status === "authoring",
      );
      return hasAuthoring ? 2500 : false;
    },
  });

  const profileReview = useQuery({
    queryKey: ["profile-review"],
    enabled: Boolean(user?.onboarding_completed),
    queryFn: () => api<ProfileReview>("/onboarding/review"),
  });

  const assessments = useQuery({
    queryKey: ["me-assessments"],
    queryFn: () => api<{ dashboard: {
      completed_interviews: number;
      average_score: number | null;
      strongest_skills: string[];
      skills_needing_improvement: string[];
      recommended_topics: string[];
    }; assessments: AssessmentSummary[] }>("/me/assessments"),
  });

  const career = useQuery({
    queryKey: ["career-intelligence"],
    enabled: Boolean(user?.onboarding_completed),
    queryFn: () => api<CareerIntelligence>("/me/career-intelligence"),
    retry: false,
  });

  const openSessions = useQuery({
    queryKey: ["me-open-sessions"],
    queryFn: () => api<OpenSessionRow[]>("/me/open-sessions"),
  });

  const trackList = tracks.data ?? [];
  const focusTrackId = trackList.find((t) => !t.archived)?.id;

  const weaknesses = useQuery({
    queryKey: ["weaknesses", focusTrackId],
    enabled: Boolean(focusTrackId),
    retry: false,
    queryFn: () => api<TrackWeaknesses>(`/tracks/${focusTrackId}/weaknesses`),
  });

  const assessmentList = assessments.data?.assessments ?? [];
  const dash = assessments.data?.dashboard;
  const review = profileReview.data ?? user?.profile_review;

  const topicOptions = useMemo(() => {
    return [...new Set((tracks.data ?? []).map((t) => t.subject))].sort();
  }, [tracks.data]);

  const byTrack = useMemo(() => {
    const map = new Map<
      string,
      { attempts: number; best: number | null; latest: AssessmentSummary | null }
    >();
    for (const a of assessments.data?.assessments ?? []) {
      const cur = map.get(a.track_id) ?? {
        attempts: 0,
        best: null as number | null,
        latest: null as AssessmentSummary | null,
      };
      cur.attempts += 1;
      if (a.overall_score != null) {
        cur.best =
          cur.best == null ? a.overall_score : Math.max(cur.best, a.overall_score);
      }
      if (!cur.latest || new Date(a.created_at) > new Date(cur.latest.created_at)) {
        cur.latest = a;
      }
      map.set(a.track_id, cur);
    }
    return map;
  }, [assessments.data]);

  const filteredTracks = useMemo(() => {
    let list = [...(tracks.data ?? [])];
    const q = search.trim().toLowerCase();
    if (q) {
      list = list.filter(
        (t) =>
          t.subject.toLowerCase().includes(q) ||
          (t.company ?? "").toLowerCase().includes(q) ||
          t.track_type.toLowerCase().includes(q),
      );
    }
    if (topicFilter !== "all") {
      list = list.filter((t) => t.subject === topicFilter);
    }
    list.sort((a, b) => {
      if (sortKey === "oldest") {
        return new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
      }
      if (sortKey === "highest_score") {
        const sa = byTrack.get(a.id)?.best ?? -1;
        const sb = byTrack.get(b.id)?.best ?? -1;
        return sb - sa;
      }
      return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
    });
    return list;
  }, [tracks.data, search, topicFilter, sortKey, byTrack]);

  const visibleAssessments = assessmentList.filter((item) => !item.track_archived);
  const activeTrackCount = trackList.filter((item) => !item.archived).length;
  const comparableProgress = career.data?.progress?.available === true;
  const progressLabel = comparableProgress ? scoreDelta(visibleAssessments) : null;
  const progressUnavailableNote =
    career.data?.progress?.comparison_note ||
    career.data?.progress?.reason ||
    (visibleAssessments.length < 2
      ? "Need more comparable interviews before showing a trend"
      : null);
  const recent = visibleAssessments.slice(0, 5);
  const avgScore = dash?.average_score ?? null;
  const interviewsTaken = dash?.completed_interviews ?? 0;
  const openList = openSessions.data ?? [];
  const inProgressCount = openList.length;
  const readinessScore = career.data?.career_readiness?.evidence_index ?? null;
  const readinessLevel = career.data?.career_readiness?.level;
  const readinessSummary = career.data?.career_readiness?.summary;
  const targetRole =
    career.data?.assessment?.role ||
    career.data?.career_readiness?.target_role ||
    user?.preparation_preferences?.target_role ||
    null;
  const interviewsThisWeek = visibleAssessments.filter(
    (a) => new Date(a.created_at).getTime() >= nowMs - 7 * 24 * 60 * 60 * 1000,
  ).length;
  const trend = career.data?.progress?.session_score_trend;
  const chartPoints: ChartPoint[] =
    trend && trend.length > 0
      ? trend.slice(-5).map((row, idx) => ({
          label: `Interview ${idx + 1}`,
          overall: row.overall_score ?? null,
          technical: null,
        }))
      : [...visibleAssessments]
          .sort(
            (a, b) =>
              new Date(a.created_at).getTime() - new Date(b.created_at).getTime(),
          )
          .slice(-5)
          .map((a, idx) => ({
            label: `Interview ${idx + 1}`,
            overall: a.overall_score,
            technical: null,
          }));

  const strengthItems =
    career.data?.strengths?.length
      ? career.data.strengths.slice(0, 4).map((s) => s.concept)
      : (dash?.strongest_skills ?? []).slice(0, 4);
  const improveItems =
    career.data?.improvement_areas?.length
      ? career.data.improvement_areas.slice(0, 4).map((s) => s.concept)
      : (dash?.skills_needing_improvement ?? []).slice(0, 4);

  const roadmapSteps: DashboardRoadmapStep[] =
    (review?.roadmap?.length ?? 0) > 0
      ? review!.roadmap.slice(0, 4)
      : (career.data?.roadmap ?? []).slice(0, 4).map((step, i) => ({
          id: `career-${step.order ?? i}`,
          title: step.topic || `Step ${i + 1}`,
          why: step.reason || "",
          topics: [] as string[],
          practise: step.activity || "",
          track_type: "topic",
          subject: step.track_subject || step.topic || "",
          action_label: "Start practice",
          priority: step.priority,
          // Career roadmap has no completion flag — do not invent one.
          completion: undefined as RoadmapCompletion | undefined,
          evidence:
            step.supporting_evidence || formatEvidenceBasis(step.evidence_basis),
        }));
  const primaryNext: NextAction | null =
    review?.next_action ||
    (career.data?.next_actions?.[0]
      ? {
          title: career.data.next_actions[0].title,
          reason: career.data.next_actions[0].reason,
          action_label: career.data.next_actions[0].action_label,
          href: career.data.next_actions[0].href,
          kind: undefined,
        }
      : null);

  const readinessLevelLabel: Record<string, string> = {
    insufficient_evidence: "Insufficient evidence",
    early: "Early signal",
    building: "Building",
    developing: "Developing",
    needs_focused_practice: "Needs focus",
    strong_evidence: "Strong preparation",
  };
  const openSessionsErrorMessage =
    openSessions.error instanceof ApiError
      ? openSessions.error.message
      : openSessions.error instanceof Error
        ? openSessions.error.message
        : "Could not load open interviews.";
  const assessmentsErrorMessage =
    assessments.error instanceof ApiError
      ? assessments.error.message
      : assessments.error instanceof Error
        ? assessments.error.message
        : "Could not load assessments.";

  return {
    tracks,
    profileReview,
    assessments,
    career,
    openSessions,
    weaknesses,
    focusTrackId,
    trackList,
    assessmentList,
    dash,
    review,
    topicOptions,
    byTrack,
    filteredTracks,
    activeTrackCount,
    comparableProgress,
    progressLabel,
    progressUnavailableNote,
    recent,
    visibleAssessments,
    avgScore,
    interviewsTaken,
    interviewsThisWeek,
    openList,
    inProgressCount,
    readinessScore,
    readinessLevel,
    readinessLevelLabel,
    readinessSummary,
    targetRole,
    chartPoints,
    strengthItems,
    improveItems,
    roadmapSteps,
    primaryNext,
    openSessionsErrorMessage,
    assessmentsErrorMessage,
  };
}
