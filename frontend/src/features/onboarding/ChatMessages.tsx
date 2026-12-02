import { Link } from "react-router-dom";
import { isLlmNotConfigured } from "../../components/llmNotConfigured";
import GoalDiscovery from "../../components/GoalDiscovery";
import CoachAvatar, { TypingIndicator } from "./CoachAvatar";
import { coachErrorCopy, isNearBottom, messageKey } from "./helpers";
import type { useOnboardingState } from "./useOnboardingState";

type Ctx = ReturnType<typeof useOnboardingState>;

export default function ChatMessages({ ctx }: { ctx: Ctx }) {
  const {
    state,
    messages,
    historyAnchor,
    stillThinking,
    takingMoment,
    chat,
    finished,
    vaultItems,
    vaultChips,
    phase,
    showGoalMenu,
    prefs,
    goalsReady,
    goalsBusy,
    confirmGoals,
    saveGoals,
    finish,
    coachError,
    errorBanner,
    retryCountdown,
    busy,
    retryCoach,
    countdownTimerRef,
    autoRetryRef,
    setRetryCountdown,
    messagesRef,
    stickToBottomRef,
    setShowNewPill,
  } = ctx;

  return (
    <div
      ref={messagesRef}
      role="log"
      aria-live="polite"
      aria-relevant="additions"
      data-testid="onboarding-messages"
      onScroll={() => {
        const panel = messagesRef.current;
        if (!panel) return;
        const near = isNearBottom(panel);
        stickToBottomRef.current = near;
        if (near) setShowNewPill(false);
      }}
      className="min-h-0 flex-1 space-y-4 overflow-x-hidden overflow-y-auto overscroll-contain px-4 py-5 sm:px-6 sm:py-6"
    >
      {messages.length === 0 && (
        <div className="rounded-2xl border border-dashed border-line bg-accent-soft/40 px-5 py-10 text-center">
          <div className="mx-auto mb-3 flex justify-center">
            <CoachAvatar mood="happy" size="lg" />
          </div>
          <p className="text-sm font-medium text-ink">
            {finished
              ? "What would you like to update?"
              : vaultItems.length > 0
                ? "Ready when you are"
                : "Hi! Upload a resume or say hello"}
          </p>
          <p className="mx-auto mt-1.5 max-w-sm text-xs leading-relaxed text-ink-soft">
            {finished
              ? "New skills, projects, or education details go straight into your vault."
              : vaultItems.length > 0
                ? "We'll chat about your experience one question at a time."
                : "Use Upload Resume above, or tell me about a project you've built."}
          </p>
        </div>
      )}
      {messages.map((m, i) => {
        const key = messageKey(m.role, m.content, i);
        const isNew =
          m.role !== "pending" && historyAnchor !== null && i >= historyAnchor;
        const enterClass =
          isNew && m.role === "user"
            ? "coach-bubble-enter-user"
            : isNew
              ? "coach-bubble-enter-assistant"
              : "";
        const prevRole = i > 0 ? messages[i - 1]?.role : null;
        const showAvatar =
          m.role !== "user" && (i === 0 || prevRole === "user" || prevRole === undefined);
        return (
          <div
            key={key}
            className={`flex max-w-[92%] gap-2.5 sm:max-w-[min(90%,42rem)] ${m.role === "user" ? "ml-auto flex-row-reverse" : "mr-auto"
              } ${enterClass}`}
          >
            {m.role !== "user" && (
              <div className="w-8 shrink-0">
                {showAvatar ? (
                  <CoachAvatar size="sm" mood={m.role === "pending" ? "thinking" : "idle"} />
                ) : null}
              </div>
            )}
            <div className="min-w-0">
              <div
                className={`min-w-0 break-words rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap shadow-sm [overflow-wrap:anywhere] ${m.role === "user"
                  ? "rounded-br-md bg-accent text-white"
                  : m.role === "pending"
                    ? "rounded-bl-md border border-line bg-accent-soft/60 text-ink-soft"
                    : "rounded-bl-md border border-line/80 bg-accent-soft/35 text-ink"
                  }`}
              >
                {m.role === "pending" ? (
                  <div>
                    <TypingIndicator />
                    {takingMoment && chat.isPending && (
                      <p className="mt-1.5 text-[11px] text-ink-soft" data-testid="taking-a-moment">
                        Taking a moment…
                      </p>
                    )}
                    {stillThinking && chat.isPending && (
                      <p className="mt-1.5 text-[11px] text-ink-soft" data-testid="still-thinking">
                        Still thinking… this can take a moment
                      </p>
                    )}
                  </div>
                ) : (
                  m.content
                )}
              </div>
              {m.role === "user" &&
                ctx.pendingUser?.status === "failed" &&
                ctx.pendingUser.content === m.content && (
                  <p className="mt-1 text-right text-[11px] font-medium text-amber-700" data-testid="message-not-delivered">
                    Not delivered
                  </p>
                )}
            </div>
          </div>
        );
      })}

      {vaultChips.length > 0 && (
        <div
          className="flex flex-wrap gap-2 pl-10"
          data-testid="vault-add-chips"
          aria-live="polite"
        >
          {vaultChips.map((chip) => (
            <span
              key={chip.id}
              className="coach-vault-chip inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-[11px] font-medium text-emerald-800"
            >
              <svg viewBox="0 0 16 16" className="h-3.5 w-3.5 shrink-0" aria-hidden>
                <circle cx="8" cy="8" r="7" fill="#10b981" opacity="0.2" />
                <path d="M4.5 8.2 7 10.6 11.5 5.5" fill="none" stroke="#059669" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              Added to your profile: {chip.title}
            </span>
          ))}
        </div>
      )}

      {(phase === "goals" || phase === "ready" || showGoalMenu) && !finished && (
        <div className="rounded-2xl border border-line/80 bg-surface/90 p-3">
          <GoalDiscovery
            options={state.data?.goal_interest_options ?? []}
            preferences={prefs}
            suggestedSkills={state.data?.suggested_skills ?? []}
            suggestedProjects={state.data?.suggested_projects ?? []}
            suggestedRoles={state.data?.suggested_roles ?? []}
            suggestedTechnicalAreas={state.data?.suggested_technical_areas ?? []}
            projectOptions={state.data?.project_options ?? []}
            projectAspectOptions={state.data?.project_aspect_options ?? []}
            resumeHighlights={state.data?.resume_highlights}
            nextGoalFollowup={state.data?.next_goal_followup}
            followupsComplete={state.data?.followups_complete}
            phase={phase}
            showGoalMenu={Boolean(state.data?.show_goal_menu) || !prefs?.interests?.length}
            goalsReady={goalsReady}
            pending={goalsBusy || confirmGoals.isPending || finish.isPending}
            confirmPending={confirmGoals.isPending}
            confirmError={
              confirmGoals.error instanceof Error ? confirmGoals.error.message : null
            }
            onSaveInterests={(interests) => saveGoals.mutate({ interests })}
            onSaveDetails={(patch) => saveGoals.mutate(patch)}
            onConfirmGoals={() => {
              if (confirmGoals.isPending) return;
              confirmGoals.mutate();
            }}
            onConfirmAndStart={() => finish.mutate()}
          />
        </div>
      )}

      {(coachError || ctx.pendingUser?.status === "failed") && !chat.isPending && (
        <div
          data-testid="onboarding-chat-error"
          role="alert"
          className="ml-10 max-w-md rounded-2xl border border-amber-200 bg-amber-50 px-3.5 py-3 text-sm text-amber-950"
        >
          <p>{errorBanner || (coachError ? coachErrorCopy(coachError).text : "")}</p>
          {isLlmNotConfigured(coachError) && (
            <Link
              to="/profile#ai-providers"
              data-testid="onboarding-add-key"
              className="mt-1 inline-block text-xs font-semibold text-accent-ink underline"
            >
              Add a key in Profile
            </Link>
          )}
          {retryCountdown != null && (
            <p className="mt-1 text-xs text-amber-900/80" data-testid="retry-countdown">
              Retrying in {retryCountdown} second
              {retryCountdown === 1 ? "" : "s"}…
            </p>
          )}
          <div className="mt-2 flex flex-wrap gap-2">
            <button
              type="button"
              data-testid="onboarding-chat-retry"
              disabled={busy || retryCountdown != null}
              onClick={retryCoach}
              className="rounded-md bg-accent px-3 py-1.5 text-xs font-semibold text-white hover:bg-accent-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:opacity-50"
            >
              Try Again
            </button>
            {retryCountdown != null && (
              <button
                type="button"
                data-testid="onboarding-chat-cancel-retry"
                className="rounded-md border border-amber-300 bg-surface px-3 py-1.5 text-xs font-medium text-amber-950"
                onClick={() => {
                  if (countdownTimerRef.current) {
                    window.clearInterval(countdownTimerRef.current);
                    countdownTimerRef.current = null;
                  }
                  if (autoRetryRef.current) {
                    autoRetryRef.current.used = true;
                  }
                  setRetryCountdown(null);
                }}
              >
                Cancel
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
