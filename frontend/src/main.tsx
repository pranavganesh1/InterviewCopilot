import { StrictMode, useState, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import "./index.css";
import App from "./App";
import ErrorBoundary from "./components/ErrorBoundary";
import LeaveGuardProvider from "./components/LeaveGuardProvider";
import { AuthProvider, useAuth } from "./context/AuthContext";

function AccountQueries({ children }: { children: ReactNode }) {
  const [client] = useState(() => new QueryClient({
    defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
  }));
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

function AccountScope({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  // Late responses from a previous account can only reach its detached client.
  return <AccountQueries key={user?.id ?? "guest"}>{children}</AccountQueries>;
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <ErrorBoundary>
      <AuthProvider>
        <AccountScope>
          <BrowserRouter>
            <LeaveGuardProvider>
              <App />
            </LeaveGuardProvider>
          </BrowserRouter>
        </AccountScope>
      </AuthProvider>
    </ErrorBoundary>
  </StrictMode>,
);
