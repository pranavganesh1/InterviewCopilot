import ConversationHistory from "../components/ConversationHistory";
import StartInterviewModal from "../components/StartInterviewModal";
import { VaultSidebar } from "../components/VaultSidebar";
import ChatComposer from "../features/onboarding/ChatComposer";
import ChatMessages from "../features/onboarding/ChatMessages";
import CoachAvatar from "../features/onboarding/CoachAvatar";
import MobilePaneSwitcher from "../features/onboarding/MobilePaneSwitcher";
import {
  ResumePanel,
  ResumeUploadBar,
  ResumeUploadStatus,
} from "../features/onboarding/ResumeUpload";
import StartOfferDialog from "../features/onboarding/StartOfferDialog";
import ToastStack from "../features/onboarding/ToastStack";
import { useOnboardingEffects } from "../features/onboarding/useOnboardingEffects";
import { useOnboardingState } from "../features/onboarding/useOnboardingState";
import { DeepDiveProgress } from "../features/onboarding-deep-dive";

export default function OnboardingPage() {
  const ctx = useOnboardingState();
  useOnboardingEffects(ctx);

  return (
    <div
      className="relative flex min-h-0 flex-1 flex-col overflow-hidden"
      data-testid="onboarding-page"
      style={ctx.keyboardInset ? { paddingBottom: ctx.keyboardInset } : undefined}
    >
      <div
        className="pointer-events-none absolute -left-20 top-4 h-64 w-64 rounded-full bg-accent/10 blur-3xl"
        aria-hidden
      />
      <div
        className="pointer-events-none absolute -right-16 bottom-8 h-72 w-72 rounded-full bg-accent-soft blur-3xl"
        aria-hidden
      />

      <div
        className="relative z-10 mb-2.5 shrink-0 space-y-1.5"
        data-testid="resume-upload-bar"
      >
        <ResumeUploadBar
          uploadPending={ctx.upload.isPending}
          dragOver={ctx.dragOver}
          resumeFile={ctx.resumeFile}
          uploadData={ctx.upload.data}
          uploadError={ctx.uploadError}
          uploadHints={ctx.uploadHints}
          finished={ctx.finished}
          profilePercent={ctx.profilePercent}
          resumeInputRef={ctx.resumeInputRef}
          onPick={ctx.pickResume}
          onDragOver={ctx.setDragOver}
          onRetry={() => {
            ctx.upload.reset();
            if (ctx.resumeFile) ctx.upload.mutate(ctx.resumeFile);
            else ctx.resumeInputRef.current?.click();
          }}
        />
        <ResumeUploadStatus
          resumeFile={ctx.resumeFile}
          uploadData={ctx.upload.data}
          uploadError={ctx.uploadError}
          uploadHints={ctx.uploadHints}
          onRetry={() => {
            ctx.upload.reset();
            if (ctx.resumeFile) ctx.upload.mutate(ctx.resumeFile);
            else ctx.resumeInputRef.current?.click();
          }}
        />
      </div>

      <MobilePaneSwitcher
        mobilePane={ctx.mobilePane}
        profilePercent={ctx.profilePercent}
        onSelect={ctx.setMobilePane}
      />

      <div className="relative z-10 grid min-h-0 flex-1 gap-3 overflow-hidden lg:grid-cols-[minmax(0,65fr)_minmax(0,35fr)] lg:gap-4">
        <section
          data-testid="onboarding-chat-panel"
          aria-label="Coach chat"
          className={`flex min-h-0 min-w-0 flex-col overflow-hidden rounded-3xl border border-line/70 bg-surface shadow-card ${ctx.mobilePane === "chat" ? "flex" : "hidden lg:flex"
            }`}
        >
          {ctx.state.data?.conversation_mode === "deep_dive" && ctx.deepDive.data ? (
            <DeepDiveProgress status={ctx.deepDive.data} />
          ) : null}
          <div className="flex shrink-0 items-center justify-between gap-3 border-b border-line/70 px-4 py-3 sm:px-5">
            <div className="flex min-w-0 items-center gap-3">
              <div className="relative">
                <CoachAvatar mood={ctx.coachMood} />
                <span
                  className={`absolute bottom-0 right-0 h-2.5 w-2.5 rounded-full ring-2 ring-surface ${ctx.busy ? "bg-amber-400 coach-status-pulse" : "bg-emerald-500"
                    }`}
                  aria-hidden
                />
              </div>
              <div className="min-w-0">
                <h2 className="truncate text-sm font-semibold text-ink">Chanakya</h2>
                <p className="truncate text-xs text-ink-soft">
                  {ctx.state.data?.conversation_title || "Interview Coach"}
                </p>
              </div>
            </div>
            <div className="flex shrink-0 items-center gap-2">
              <ConversationHistory
                conversations={ctx.state.data?.conversations}
                activeId={ctx.state.data?.conversation_id}
                disabled={ctx.busy || ctx.upload.isPending}
              />
              <span
                data-testid="onboarding-status-chip"
                title={
                  ctx.finished && ctx.state.data?.onboarding_completed_at
                    ? `Completed ${new Date(ctx.state.data.onboarding_completed_at).toLocaleString()}`
                    : undefined
                }
                className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-medium ring-1 ${ctx.finished
                  ? "bg-emerald-50 text-emerald-800 ring-emerald-200"
                  : "bg-accent-soft text-accent-strong ring-accent/20"
                  }`}
              >
                {ctx.finished ? (
                  <svg viewBox="0 0 16 16" className="h-3.5 w-3.5" aria-hidden>
                    <path d="M3.5 8.2 6.8 11.3 12.5 4.8" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                ) : null}
                {ctx.finished ? "Onboarding complete" : "In progress"}
              </span>
            </div>
          </div>

          <div className="relative flex min-h-0 min-w-0 flex-1 flex-col">
            <ChatMessages ctx={ctx} />

            {ctx.showNewPill && (
              <button
                type="button"
                data-testid="new-message-pill"
                aria-label="Jump to new message"
                onClick={() => ctx.scrollMessagesToBottom("smooth")}
                className="absolute bottom-3 left-1/2 z-10 -translate-x-1/2 inline-flex items-center gap-1.5 rounded-full bg-accent px-3 py-1.5 text-xs font-semibold text-white shadow-md hover:bg-accent-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
              >
                New message
                <svg viewBox="0 0 16 16" className="h-3.5 w-3.5" aria-hidden>
                  <path d="M4 6.5 8 10.5 12 6.5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
            )}
          </div>

          <ChatComposer ctx={ctx} />
        </section>

        <aside
          className={`min-h-0 min-w-0 ${ctx.mobilePane === "profile" ? "flex" : "hidden lg:flex"
            }`}
          aria-label="Profile vault"
        >
          <VaultSidebar
            items={ctx.vaultItems}
            loading={ctx.state.isLoading}
            errorMessage={ctx.state.error instanceof Error ? ctx.state.error.message : null}
            onRetry={() => ctx.state.refetch()}
            percentComplete={ctx.profilePercent}
            nextHint={ctx.nextHint}
            finished={ctx.finished}
            canStartPreparing={ctx.canStartPreparing}
            finishPending={ctx.finish.isPending}
            finishError={ctx.finish.error instanceof Error ? ctx.finish.error.message : null}
            onGoToTracks={() => ctx.navigate("/", { replace: true })}
            onFinish={() => ctx.finish.mutate()}
            resumePanel={
              <ResumePanel
                hasResumeSignal={ctx.hasResumeSignal}
                resumeInputRef={ctx.resumeInputRef}
              />
            }
          />
        </aside>
      </div>

      <ToastStack
        toasts={ctx.toasts.toasts}
        toastTimers={ctx.toasts.toastTimers}
        keyboardInset={ctx.keyboardInset}
        onDismiss={ctx.toasts.dismissToast}
      />

      {ctx.startOffer && !ctx.startTrack && (
        <StartOfferDialog
          offer={ctx.startOffer}
          creating={ctx.startCreating}
          onDismiss={ctx.dismissStartOffer}
          onConfirm={() => void ctx.confirmStartOffer()}
        />
      )}

      <StartInterviewModal
        track={ctx.startTrack}
        onClose={() => {
          ctx.setStartTrack(null);
          if (ctx.finished) ctx.navigate("/", { replace: true });
        }}
      />
    </div>
  );
}
