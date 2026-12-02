export default function CoachAvatar({
  mood = "idle",
  size = "md",
}: {
  mood?: "idle" | "thinking" | "happy";
  size?: "sm" | "md" | "lg";
}) {
  const dim = size === "sm" ? "h-8 w-8" : size === "lg" ? "h-14 w-14" : "h-10 w-10";
  const eyeY = mood === "thinking" ? 11 : 10;
  const mouth =
    mood === "thinking"
      ? "M10 16.5c1.2.6 2.8.6 4 0"
      : mood === "happy"
        ? "M9.5 15.5c1.4 1.6 3.6 1.6 5 0"
        : "M10 16c1.3.8 2.7.8 4 0";
  return (
    <div
      className={`${dim} shrink-0 overflow-hidden rounded-full bg-gradient-to-b from-violet-100 to-accent-soft shadow-sm ring-2 ring-surface ${mood === "thinking" ? "coach-avatar-thinking" : ""
        }`}
      aria-hidden
    >
      <svg viewBox="0 0 24 24" className="h-full w-full">
        <circle cx="12" cy="12" r="11" fill="#e9e0f7" />
        <circle cx="12" cy="12" r="9.2" fill="#f3effa" />
        <circle cx="9" cy={eyeY} r="1.15" fill="#3b2a66" />
        <circle cx="15" cy={eyeY} r="1.15" fill="#3b2a66" />
        <circle cx="9.35" cy={eyeY - 0.35} r="0.35" fill="#fff" />
        <circle cx="15.35" cy={eyeY - 0.35} r="0.35" fill="#fff" />
        <path d={mouth} fill="none" stroke="#7c5cbf" strokeWidth="1.2" strokeLinecap="round" />
        {mood === "happy" && (
          <>
            <circle cx="7.2" cy="13.2" r="1.1" fill="#c4b5e8" opacity="0.55" />
            <circle cx="16.8" cy="13.2" r="1.1" fill="#c4b5e8" opacity="0.55" />
          </>
        )}
      </svg>
    </div>
  );
}

export function TypingIndicator() {
  return (
    <span
      className="inline-flex items-center gap-1 px-0.5"
      data-testid="typing-indicator"
      aria-label="Coach is typing"
    >
      <span className="coach-typing-dot h-1.5 w-1.5 rounded-full bg-accent" />
      <span className="coach-typing-dot h-1.5 w-1.5 rounded-full bg-accent" />
      <span className="coach-typing-dot h-1.5 w-1.5 rounded-full bg-accent" />
    </span>
  );
}
