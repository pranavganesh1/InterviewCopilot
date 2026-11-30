import { Component, type ErrorInfo, type ReactNode } from "react";
import { Link } from "react-router-dom";

interface Props {
  children: ReactNode;
  /** Changing this value (normally the pathname) clears a stale error. */
  resetKey?: string;
}

interface State {
  hasError: boolean;
  /** Last route key seen, so a route change can clear a stale error. */
  prevResetKey?: string;
}

/**
 * Contains render/chunk failures to a single route so the rest of the SPA
 * (sidebar, header, auth, query cache) stays alive. The app-wide boundary in
 * main.tsx remains the last line of defence for failures outside a route.
 */
export default class RouteErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  // Reset on a route change in the derivation phase rather than in
  // componentDidUpdate. Same user-visible outcome (the new route renders),
  // but without the extra setState-driven render after an error.
  static getDerivedStateFromProps(
    props: Props,
    state: State,
  ): Partial<State> | null {
    if (props.resetKey !== state.prevResetKey) {
      return { prevResetKey: props.resetKey, hasError: false };
    }
    return null;
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // Surface the failure in devtools without leaking user content.
    console.error("Route render error:", error, info.componentStack);
  }

  private reset = (): void => {
    this.setState({ hasError: false });
  };

  render() {
    if (!this.state.hasError) {
      return this.props.children;
    }

    return (
      <div
        className="grid min-h-[60vh] w-full place-items-center px-4 py-10"
        role="alert"
        data-testid="route-error-boundary"
      >
        <div className="w-full max-w-md rounded-2xl border border-line bg-surface p-6 text-center shadow-card">
          <h1 className="text-lg font-semibold text-ink">Something went wrong</h1>
          <p className="mt-2 text-sm text-ink-soft">
            An unexpected error occurred while rendering this view. The rest of
            your session is still here.
          </p>
          <div className="mt-5 flex flex-wrap items-center justify-center gap-3">
            <button
              type="button"
              data-testid="route-error-retry"
              onClick={this.reset}
              className="rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white transition hover:bg-accent-strong"
            >
              Try again
            </button>
            <Link
              to="/"
              data-testid="route-error-dashboard"
              className="rounded-md border border-line bg-surface px-4 py-2 text-sm font-medium text-ink transition hover:bg-page"
            >
              Back to dashboard
            </Link>
          </div>
        </div>
      </div>
    );
  }
}
