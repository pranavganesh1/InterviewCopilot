import { Link } from "react-router-dom";

interface Props {
  message: string;
  trackId: string | undefined;
  onRetry: () => void;
}

export default function SessionError({ message, trackId, onRetry }: Props) {
  return (
    <div
      className="mx-auto flex min-h-0 w-full max-w-lg flex-1 flex-col items-stretch justify-center gap-4 px-4 py-8"
      data-testid="interview-session-error"
    >
      <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-4 text-sm text-red-800">
        <p className="font-semibold text-red-900">Couldn’t load this interview</p>
        <p className="mt-1 text-red-800/90">{message}</p>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          data-testid="interview-session-retry"
          onClick={onRetry}
          className="inline-flex min-h-11 items-center justify-center rounded-md bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-strong"
        >
          Retry
        </button>
        <Link
          to={trackId ? `/tracks/${trackId}` : "/"}
          data-testid="interview-session-back"
          className="text-sm font-medium text-accent-fg hover:underline"
        >
          ← Back to track
        </Link>
      </div>
    </div>
  );
}
