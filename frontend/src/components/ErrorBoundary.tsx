import { Component, type ErrorInfo, type ReactNode } from "react";

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
}

export default class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // Surface unexpected render/chunk errors in browser devtools without crashing silently.
    console.error("Unhandled UI error:", error, info.componentStack);
  }

  render() {
    if (!this.state.hasError) {
      return this.props.children;
    }

    return (
      <div className="grid min-h-screen place-items-center bg-page px-4 text-ink">
        <div className="w-full max-w-md rounded-lg border border-line bg-surface p-6 text-center shadow-card">
          <h1 className="text-lg font-semibold">Something went wrong</h1>
          <p className="mt-2 text-sm text-ink-soft">
            An unexpected error occurred while rendering this view.
          </p>
          <div className="mt-5 flex items-center justify-center gap-3">
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white transition hover:bg-accent-strong"
            >
              Reload page
            </button>
            <a
              href="/"
              className="rounded-md border border-line bg-surface px-4 py-2 text-sm font-medium text-ink transition hover:bg-page"
            >
              Back to tracks
            </a>
          </div>
        </div>
      </div>
    );
  }
}
