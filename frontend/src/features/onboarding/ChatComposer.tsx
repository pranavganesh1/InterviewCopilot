import ConversationStarters from "../../components/ConversationStarters";
import EmojiPicker from "../../components/EmojiPicker";
import type { useOnboardingState } from "./useOnboardingState";

type Ctx = ReturnType<typeof useOnboardingState>;

export default function ChatComposer({ ctx }: { ctx: Ctx }) {
  const {
    nudge,
    busy,
    setNudge,
    setInput,
    bumpActivity,
    textareaRef,
    showQuickChips,
    startersVisible,
    starters,
    setLastStarterId,
    forceScrollRef,
    starter,
    send,
    state,
    vaultItems,
    suggestedReplies,
    finished,
    setShowStartersOverride,
    phase,
    emojiOpen,
    setEmojiOpen,
    insertEmoji,
    input,
  } = ctx;

  return (
    <div
      data-testid="onboarding-chat-composer"
      className="shrink-0 border-t border-line/70 bg-surface/90 p-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] sm:p-4"
    >
      {nudge && !busy && (
        <div data-testid="idle-nudge" className="mb-2 rounded-2xl border border-accent/20 bg-accent-soft/60 px-3 py-2">
          <div className="flex items-start justify-between gap-2">
            <p className="text-xs text-ink">{nudge.text}</p>
            <button
              type="button"
              aria-label="Dismiss suggestion"
              className="text-ink-faint hover:text-ink"
              onClick={() => setNudge(null)}
            >
              ×
            </button>
          </div>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {nudge.chips.map((chip) => (
              <button
                key={chip}
                type="button"
                data-testid="idle-nudge-chip"
                className="min-h-9 rounded-full border border-accent/25 bg-surface px-2.5 text-[11px] font-medium text-accent-strong focus-visible:outline-2 focus-visible:outline-accent"
                onClick={() => {
                  setInput(chip);
                  setNudge(null);
                  bumpActivity();
                  requestAnimationFrame(() => textareaRef.current?.focus());
                }}
              >
                {chip}
              </button>
            ))}
          </div>
        </div>
      )}
      {showQuickChips && (
        <div className="mb-2 space-y-2">
          {startersVisible && (
            <ConversationStarters
              starters={starters}
              skills={state.data?.suggested_skills ?? []}
              projects={state.data?.suggested_projects ?? []}
              vaultItems={vaultItems}
              activeMode={state.data?.conversation_mode}
              pending={busy}
              onSelectStarter={(id) => {
                setLastStarterId(id);
                forceScrollRef.current = true;
                starter.mutate(id);
              }}
              onExploreSkill={(skill) =>
                send(
                  `I'd like to explore my skill in ${skill}. Ask me one question about how I've used it.`,
                )
              }
              onExploreProject={(project) =>
                send(
                  `Let's explore my project “${project}”. Ask follow-ups based only on what's in my vault.`,
                )
              }
            />
          )}
          {suggestedReplies.length > 0 && !finished && (
            <div className="flex flex-wrap gap-2" data-testid="suggested-replies">
              {suggestedReplies.map((reply) => (
                <button
                  key={reply}
                  type="button"
                  disabled={busy}
                  onClick={() => send(reply)}
                  className="min-h-9 rounded-full border border-accent/25 bg-accent-soft/70 px-3 py-1.5 text-xs font-medium text-accent-strong transition hover:bg-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:opacity-50"
                >
                  {reply}
                </button>
              ))}
            </div>
          )}
        </div>
      )}
      <div className="mb-2 flex flex-wrap gap-2">
        {!finished && (
          <button
            type="button"
            className="rounded-md px-2 py-1 text-[11px] font-medium text-ink-soft hover:bg-page hover:text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
            onClick={() => setShowStartersOverride(true)}
          >
            Change topic
          </button>
        )}
        {!finished && phase !== "profile" && (
          <button
            type="button"
            className="rounded-md px-2 py-1 text-[11px] font-medium text-ink-soft hover:bg-page hover:text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
            onClick={() => send("Let's go back to reviewing my vault profile for a moment.")}
          >
            Return to profile review
          </button>
        )}
        {!finished && (
          <button
            type="button"
            className="rounded-md px-2 py-1 text-[11px] font-medium text-ink-soft hover:bg-page hover:text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
            onClick={() => send("I'd like to skip this question and move on.")}
          >
            Skip this question
          </button>
        )}
      </div>
      <div className="flex items-end gap-2">
        <div className="relative shrink-0">
          <button
            type="button"
            data-testid="emoji-picker-button"
            aria-label="Insert emoji"
            aria-expanded={emojiOpen}
            disabled={busy}
            onClick={() => setEmojiOpen((v) => !v)}
            className="min-h-11 min-w-11 rounded-xl border border-line bg-page/40 text-base leading-none hover:bg-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:opacity-40"
          >
            😊
          </button>
          <EmojiPicker
            open={emojiOpen}
            onClose={() => setEmojiOpen(false)}
            onPick={insertEmoji}
          />
        </div>
        <textarea
          ref={textareaRef}
          rows={1}
          value={input}
          onChange={(e) => {
            setInput(e.target.value.slice(0, 4000));
            if (nudge) setNudge(null);
            bumpActivity();
          }}
          onKeyDown={(e) => {
            bumpActivity();
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              send();
            }
          }}
          placeholder={
            finished
              ? "Add or correct a project, skill, or education detail…"
              : state.data?.has_resume_welcome
                ? "Type your reply…"
                : "Tell me about a project, internship, or skill…"
          }
          className="max-h-[7.5rem] min-h-11 min-w-0 flex-1 resize-none overflow-y-auto rounded-xl border border-line bg-page/40 px-4 py-2.5 text-sm leading-5 outline-none transition focus:border-accent focus:bg-surface focus:ring-2 focus:ring-accent/20 disabled:opacity-60"
          disabled={busy}
          data-testid="onboarding-chat-input"
          aria-label="Message your coach"
        />
        <button
          type="button"
          onClick={() => send()}
          disabled={busy || !input.trim()}
          data-testid="onboarding-chat-send"
          aria-label={busy ? "Sending" : "Send message"}
          className="inline-flex min-h-11 min-w-11 items-center justify-center gap-1.5 rounded-xl bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:opacity-40 sm:min-w-[4.5rem]"
        >
          {busy ? (
            <span className="h-4 w-4 motion-safe:animate-spin rounded-full border-2 border-white/30 border-t-white" aria-hidden />
          ) : (
            "Send"
          )}
        </button>
      </div>
    </div>
  );
}
