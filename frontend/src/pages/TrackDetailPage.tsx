import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import StartInterviewModal from "../components/StartInterviewModal";
import {
  api,
  type BriefContent,
  type Progression,
  type Track,
  type TrackWeaknesses,
} from "../lib/api";

const IMPORTANCE_STYLE: Record<string, string> = {
  core: "bg-accent-soft text-accent-ink",
  important: "bg-sky-100 text-sky-700",
  nice_to_have: "bg-stone-100 text-stone-600",
};

function BriefEditor({ trackId, version, content }: { trackId: string; version: number; content: BriefContent }) {
  const qc = useQueryClient();
  const [editing, setEditing] = useState(false);
  const save = useMutation({
    mutationFn: (form: FormData) => api(`/tracks/${trackId}/brief`, {
      method: "PATCH",
      body: JSON.stringify({ version, summary: form.get("summary"), candidate_angle_notes: form.get("focus") }),
    }),
    onSuccess: async () => {
      setEditing(false);
      await qc.invalidateQueries({ queryKey: ["track", trackId] });
      await qc.invalidateQueries({ queryKey: ["tracks"] });
    },
  });
  if (!editing) return <button type="button" className="mt-3 text-sm font-medium underline" onClick={() => setEditing(true)}>Edit brief</button>;
  return (
    <form className="mt-4 space-y-3 text-sm" onSubmit={(event) => {
      event.preventDefault();
      save.mutate(new FormData(event.currentTarget));
    }}>
      <p>Changes apply to future interviews. Existing sessions keep their original brief.</p>
      <label className="block">Summary
        <textarea autoFocus name="summary" required maxLength={2000} rows={4} className="mt-1 block w-full rounded border p-2" defaultValue={content.summary} />
      </label>
      <label className="block">Practice focus
        <textarea name="focus" maxLength={500} rows={2} className="mt-1 block w-full rounded border p-2" defaultValue={content.candidate_angle_notes ?? ""} />
      </label>
      {save.isError && <p role="alert">Could not save. Copy your edits and refresh to check the latest version.</p>}
      <button disabled={save.isPending} className="rounded bg-ink px-3 py-2 text-white">{save.isPending ? "Saving…" : "Save brief"}</button>
      <button className="ml-4" type="button" disabled={save.isPending} onClick={() => { save.reset(); setEditing(false); }}>Cancel</button>
    </form>
  );
}

export default function TrackDetailPage() {
  const { trackId } = useParams();
  const [startOpen, setStartOpen] = useState(false);
  const [practiceFocusWeak, setPracticeFocusWeak] = useState(false);
  const [practiceDefense, setPracticeDefense] = useState(false);

  const data = useQuery({
    queryKey: ["track", trackId],
    queryFn: () =>
      api<{ track: Track; brief: { version: number; content: BriefContent } | null }>(
        `/tracks/${trackId}`,
      ),
    // Poll every 3s while the brief is being authored so the user sees it
    // appear without a manual refresh.
    refetchInterval: (query) => {
      const status = query.state.data?.track?.brief_status;
      return status === "authoring" ? 3000 : false;
    },
  });

  const progression = useQuery({
    queryKey: ["progression", trackId],
    queryFn: () => api<Progression>(`/tracks/${trackId}/progression`),
  });

  const weaknesses = useQuery({
    queryKey: ["weaknesses", trackId],
    queryFn: () => api<TrackWeaknesses>(`/tracks/${trackId}/weaknesses`),
    retry: false,
  });

  const reauthor = useMutation({
    mutationFn: () => api(`/tracks/${trackId}/reauthor-brief`, { method: "POST" }),
    onSuccess: () => data.refetch(),
  });

  if (data.isLoading) return <p className="text-stone-500">Loading…</p>;
  if (data.error instanceof Error)
    return <p className="text-red-600">{data.error.message}</p>;

  const { track, brief } = data.data!;
  const content = brief?.content;

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs uppercase tracking-wide text-stone-400">
          {track.track_type.replace("_", " + ")}
        </p>
        <h1 className="text-xl font-semibold">{track.subject}</h1>
        {track.company && <p className="text-stone-500">{track.company}</p>}
      </div>

      {progression.data && (
        <div className="flex flex-wrap items-center gap-3 rounded-lg border border-stone-200 bg-surface px-5 py-3 text-sm">
          <span className="text-stone-500">Progression:</span>
          <span>
            {progression.data.strict_completed} strict
            {progression.data.strict_completed === 1 ? "" : "s"} completed
          </span>
          {progression.data.guided_available ? (
            <span className="rounded-md bg-emerald-100 px-2 py-0.5 text-xs font-medium text-emerald-700">
              Guided mode unlocked 🎉
            </span>
          ) : (
            <span className="rounded-md bg-stone-100 px-2 py-0.5 text-xs text-stone-500">
              Guided unlocks after 3 strict interviews ({progression.data.strict_completed} of 3 done).
            </span>
          )}
        </div>
      )}

      <section className="rounded-lg border border-line bg-surface p-5">
        <h2 className="text-sm font-semibold text-ink">Weak areas</h2>
        {weaknesses.isLoading ? (
          <p className="mt-2 text-sm text-ink-faint">Loading…</p>
        ) : weaknesses.isError ? (
          <p className="mt-2 text-sm text-ink-faint">Could not load weakness data.</p>
        ) : !weaknesses.data?.has_data || (weaknesses.data.top_weak?.length ?? 0) === 0 ? (
          <p className="mt-2 text-sm text-ink-faint">
            Complete interviews with answered questions to see weak areas.
          </p>
        ) : (
          <>
            <ul className="mt-3 space-y-2">
              {weaknesses.data.top_weak.map((row) => (
                <li
                  key={row.concept}
                  className="flex min-w-0 items-center justify-between gap-2 text-sm"
                >
                  <span className="truncate font-medium text-ink" title={row.concept}>
                    {row.concept}
                  </span>
                  <span className="shrink-0 rounded-md bg-violet-50 px-2 py-0.5 text-[11px] font-semibold uppercase text-violet-700">
                    {row.status}
                  </span>
                </li>
              ))}
            </ul>
            <button
              type="button"
              data-testid="practice-weak-areas"
              onClick={() => {
                setPracticeDefense(false);
                setPracticeFocusWeak(true);
                setStartOpen(true);
              }}
              className="mt-3 rounded-lg border border-line bg-page px-3 py-2 text-sm font-medium text-ink hover:bg-surface"
            >
              Practice weak areas
            </button>
          </>
        )}
      </section>

      {content ? (
        <div className="space-y-5">
          <section className="rounded-lg border border-stone-200 bg-surface p-5">
            <h2 className="text-sm font-semibold text-stone-500">
              Interview Brief · v{brief!.version}
            </h2>
            {content.clarification_message && (
              <p className="mt-2 rounded-md bg-amber-50 p-3 text-sm text-amber-950">
                {content.clarification_message}
              </p>
            )}
            <p className="mt-2 text-sm leading-relaxed">{content.summary}</p>
            {content.candidate_angle_notes && (
              <p className="mt-3 rounded-md bg-accent-soft p-3 text-sm text-ink">
                <span className="font-medium">Your angle: </span>
                {content.candidate_angle_notes}
              </p>
            )}
            {!track.archived && <BriefEditor key={brief!.version} trackId={track.id} version={brief!.version} content={content} />}
          </section>

          <div className="grid gap-5 md:grid-cols-2">
            <section className="rounded-lg border border-stone-200 bg-surface p-5">
              <h2 className="text-sm font-semibold text-stone-500">Competencies</h2>
              <div className="mt-3 space-y-2">
                {content.competencies.map((c) => (
                  <div key={c.name} className="text-sm">
                    <span
                      className={`rounded-md px-1.5 py-0.5 text-[11px] font-medium ${
                        IMPORTANCE_STYLE[c.importance] ?? IMPORTANCE_STYLE.nice_to_have
                      }`}
                    >
                      {c.importance.replace("_", " ")}
                    </span>{" "}
                    {c.name}
                    <p className="ml-0.5 text-xs text-stone-500">{c.description}</p>
                  </div>
                ))}
              </div>
            </section>
            <section className="rounded-lg border border-stone-200 bg-surface p-5">
              <h2 className="text-sm font-semibold text-stone-500">Question areas</h2>
              <ul className="mt-3 space-y-2 text-sm">
                {content.question_areas.map((qa) => (
                  <li key={qa.topic}>
                    <span className="font-medium">{qa.topic}</span>
                    <span className="text-stone-500"> — {qa.guidance}</span>
                  </li>
                ))}
              </ul>
            </section>
          </div>

          {content.question_bank?.length > 0 && (
            <details className="rounded-lg border border-stone-200 bg-surface p-5">
              <summary className="cursor-pointer text-sm font-semibold text-stone-700">
                Question bank ({content.question_bank.length} pre-validated questions)
              </summary>
              <div className="mt-3 space-y-3">
                {content.question_bank.map((q, i) => (
                  <div key={i} className="rounded-md border border-stone-100 p-3">
                    <div className="flex flex-wrap items-center gap-2 text-[11px]">
                      <span className="rounded-md bg-stone-100 px-1.5 py-0.5 font-medium text-stone-600">
                        {q.area}
                      </span>
                      <span
                        className={`rounded-md px-1.5 py-0.5 font-medium ${
                          q.difficulty === "advanced"
                            ? "bg-rose-100 text-rose-700"
                            : q.difficulty === "foundational"
                              ? "bg-emerald-100 text-emerald-700"
                              : "bg-amber-100 text-amber-700"
                        }`}
                      >
                        {q.difficulty}
                      </span>
                      <span className="rounded-md bg-stone-100 px-1.5 py-0.5 font-medium text-stone-600">
                        {q.type}
                      </span>
                    </div>
                    <p className="mt-1.5 text-sm">{q.question}</p>
                  </div>
                ))}
              </div>
            </details>
          )}

          <section className="rounded-lg border border-stone-200 bg-surface p-5">
            <h2 className="text-sm font-semibold text-stone-500">Preparation plan</h2>
            <ol className="mt-3 list-decimal space-y-1.5 pl-5 text-sm">
              {content.preparation_plan.map((p) => (
                <li key={p}>{p}</li>
              ))}
            </ol>
          </section>
        </div>
      ) : track.brief_status === "authoring" ? (
        <div className="flex items-center gap-3 rounded-lg border border-stone-200 bg-surface p-5">
          <span className="h-4 w-4 animate-spin rounded-full border-2 border-stone-300 border-t-accent" />
          <p className="text-sm text-stone-500">
            Generating your interview brief… this usually takes 30–60 seconds.
          </p>
        </div>
      ) : track.brief_status === "failed" ? (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-5">
          <p className="text-sm font-medium text-rose-700">Brief generation failed.</p>
          <p className="mt-1 text-sm text-rose-600">
            The LLM provider may be rate-limited. You can retry.
          </p>
          {reauthor.isError && (
            <p role="alert" className="mt-2 text-sm text-rose-700">
              {reauthor.error instanceof Error
                ? reauthor.error.message
                : "Could not retry brief generation. Please try again."}
            </p>
          )}
          <button
            type="button"
            disabled={reauthor.isPending}
            onClick={() => reauthor.mutate()}
            className="palette-fixed mt-3 rounded-lg bg-rose-600 px-4 py-2 text-sm font-medium text-white hover:bg-rose-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {reauthor.isPending ? "Retrying…" : "Retry brief generation"}
          </button>
        </div>
      ) : (
        <p className="text-sm text-stone-400">No Interview Brief yet.</p>
      )}

      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => {
            setPracticeDefense(false);
            setPracticeFocusWeak(false);
            setStartOpen(true);
          }}
          disabled={!brief}
          className="w-full rounded-lg bg-accent py-3 font-medium text-white hover:bg-accent-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto sm:px-6"
        >
          Start interview
        </button>
        <button
          type="button"
          data-testid="defend-projects-cta"
          onClick={() => {
            setPracticeFocusWeak(false);
            setPracticeDefense(true);
            setStartOpen(true);
          }}
          disabled={!brief}
          className="w-full rounded-lg border border-line bg-surface py-3 font-medium text-ink hover:bg-page focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto sm:px-6"
        >
          Defend my projects
        </button>
      </div>
      <StartInterviewModal
        track={startOpen ? { id: track.id, subject: track.subject } : null}
        initialFocusWeak={practiceFocusWeak}
        initialDefenseMode={practiceDefense}
        onClose={() => {
          setStartOpen(false);
          setPracticeFocusWeak(false);
          setPracticeDefense(false);
        }}
      />
    </div>
  );
}
