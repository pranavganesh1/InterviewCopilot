import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { lazy, Suspense, type ReactNode } from "react";
import { useAuth } from "./context/AuthContext";
import AppHeader from "./components/AppHeader";
import RouteErrorBoundary from "./components/RouteErrorBoundary";
import DashboardPage from "./pages/DashboardPage";
import OnboardingPage from "./pages/OnboardingPage";
import PreparePage from "./pages/PreparePage";
import ProgressPage from "./pages/ProgressPage";
import TrackDetailPage from "./pages/TrackDetailPage";
import TracksPage from "./pages/TracksPage";
import SignInPage from "./pages/SignInPage";

// Lazy-load heavier routes (Monaco editor in InterviewPage, reports, admin, readiness)
// to keep the initial dashboard bundle lightweight and fast.
const InterviewPage = lazy(() => import("./pages/InterviewPage"));
const ReportPage = lazy(() => import("./pages/ReportPage"));
const ProfilePage = lazy(() => import("./pages/ProfilePage"));
const ReadinessPage = lazy(() => import("./pages/ReadinessPage"));
const ConceptStudioPage = lazy(() => import("./pages/ConceptStudioPage"));
const AdminOverviewPage = lazy(() => import("./pages/AdminOverviewPage"));
const SessionInsightPage = lazy(
  () => import("./features/admin-insights/SessionInsightPage"),
);
const AdminUsersPage = lazy(() => import("./pages/AdminUsersPage"));
const AdminUserDetailPage = lazy(() => import("./pages/AdminUserDetailPage"));
const IncidentsPage = lazy(() => import("./features/admin-incidents/IncidentsPage"));
const SystemQualityPage = lazy(() => import("./features/admin-insights/SystemQualityPage"));
const AdminProvidersPage = lazy(
  () => import("./features/admin-providers/AdminProvidersPage"),
);

function AdminOnly({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  if (!user?.is_admin) return <Navigate to="/" replace />;
  return children;
}

export default function App() {
  const { user, loading } = useAuth();
  const { pathname } = useLocation();
  const isInterviewSession = /\/tracks\/[^/]+\/interview\//.test(pathname);
  const isOnboarding = pathname === "/onboarding";
  const isImmersive = isInterviewSession || isOnboarding;
  const isStudio = pathname.startsWith("/concept-studio");
  const isReadiness = pathname === "/readiness";

  // Each route gets its own boundary: a failure in one view never unmounts the
  // shell, and navigating to another pathname clears a stale error state.
  const guarded = (node: ReactNode) => (
    <RouteErrorBoundary resetKey={pathname}>{node}</RouteErrorBoundary>
  );

  if (loading) {
    return (
      <div className="grid min-h-screen place-items-center bg-page text-ink-soft">
        Loading…
      </div>
    );
  }

  if (!user) {
    return <SignInPage />;
  }

  if (isImmersive) {
    return (
      <div className="flex h-dvh flex-col overflow-hidden overflow-x-clip bg-page text-ink">
        <AppHeader />
        <main
          className={
            isOnboarding
              ? "mx-auto flex min-h-0 w-full min-w-0 max-w-[90rem] flex-1 flex-col overflow-hidden px-3 py-2 pb-[max(0.5rem,env(safe-area-inset-bottom))] sm:px-4 sm:py-3"
              : "mx-auto flex min-h-0 w-full min-w-0 max-w-6xl flex-1 flex-col overflow-hidden px-3 py-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] sm:px-4 sm:py-4"
          }
        >
          <Suspense
            fallback={
              <div className="grid flex-1 place-items-center text-sm text-ink-soft">
                Loading…
              </div>
            }
          >
            <Routes>
              <Route path="/onboarding" element={guarded(<OnboardingPage />)} />
              <Route
                path="/tracks/:trackId/interview/:sessionId"
                element={guarded(<InterviewPage />)}
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </main>
      </div>
    );
  }

  return (
    <div className="flex min-h-dvh flex-col overflow-x-clip bg-page text-ink">
      <AppHeader />
      <main className={`mx-auto w-full min-w-0 flex-1 ${isStudio ? "max-w-[100rem] px-0 py-0 sm:px-0" : isReadiness ? "max-w-[1440px] px-4 py-5 sm:px-6" : "max-w-6xl px-4 py-6 sm:px-6"}`}>
          <Suspense fallback={null}>
            <Routes>
              <Route path="/" element={guarded(<DashboardPage />)} />
              <Route path="/tracks" element={guarded(<TracksPage />)} />
              <Route path="/prepare" element={guarded(<PreparePage />)} />
              <Route path="/progress" element={guarded(<ProgressPage />)} />
              <Route path="/profile" element={guarded(<ProfilePage />)} />
              <Route path="/readiness" element={guarded(<ReadinessPage />)} />
              <Route path="/concept-studio" element={guarded(<ConceptStudioPage />)} />
              <Route
                path="/concept-studio/lessons/:lessonId"
                element={guarded(<ConceptStudioPage />)}
              />
              <Route
                path="/admin"
                element={
                  guarded(
                    <AdminOnly>
                      <AdminOverviewPage />
                    </AdminOnly>,
                  )
                }
              />
              <Route
                path="/admin/providers"
                element={
                  guarded(
                    <AdminOnly>
                      <AdminProvidersPage />
                    </AdminOnly>,
                  )
                }
              />
              <Route
                path="/admin/users"
                element={
                  guarded(
                    <AdminOnly>
                      <AdminUsersPage />
                    </AdminOnly>,
                  )
                }
              />
              <Route
                path="/admin/quality"
                element={
                  <AdminOnly>
                    <SystemQualityPage />
                  </AdminOnly>
                }
              />
              <Route
                path="/admin/incidents"
                element={
                  <AdminOnly>
                    <IncidentsPage />
                  </AdminOnly>
                }
              />
              <Route
                path="/admin/sessions/:sessionId"
                element={
                  <AdminOnly>
                    <SessionInsightPage />
                  </AdminOnly>
                }
              />
              <Route
                path="/admin/users/:userId"
                element={
                  guarded(
                    <AdminOnly>
                      <AdminUserDetailPage />
                    </AdminOnly>,
                  )
                }
              />
              <Route
                path="/tracks/:trackId"
                element={guarded(<TrackDetailPage />)}
              />
              <Route
                path="/tracks/:trackId/report/:sessionId"
                element={guarded(<ReportPage />)}
              />
              <Route
                path="*"
                element={
                  <div className="py-20 text-center">
                    <p className="text-lg font-medium">Page not found</p>
                    <Link to="/" className="text-sm text-accent-fg hover:underline">
                      ← Back to your tracks
                    </Link>
                  </div>
                }
              />
            </Routes>
          </Suspense>
      </main>
    </div>
  );
}
