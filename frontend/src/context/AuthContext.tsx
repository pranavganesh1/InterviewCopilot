import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  useRef,
  type ReactNode,
} from "react";
import { clearStudySession } from "../features/conceptStudio/catalog/progress";
import { api, type User } from "../lib/api";
import { setAuthFailureHandler } from "../lib/authRefresh";

interface AuthState {
  user: User | null;
  loading: boolean;
  refresh: () => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthState>({
  user: null,
  loading: true,
  refresh: async () => {},
  signOut: async () => {},
});

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const generation = useRef(0);
  const refresh = useCallback(async () => {
    const revision = ++generation.current;
    try {
      const identity = await api<User>("/auth/me", { cache: "no-store" });
      if (revision === generation.current) setUser(identity);
    } catch {
      if (revision === generation.current) setUser(null);
    } finally {
      if (revision === generation.current) setLoading(false);
    }
  }, []);

  const signOut = useCallback(async () => {
    try {
      await api("/auth/logout", { method: "POST" });
    } finally {
      generation.current++;
      clearStudySession();
      setLoading(false);
      setUser(null);
    }
  }, []);

  useEffect(() => {
    setAuthFailureHandler(() => {
      generation.current++;
      clearStudySession();
      setLoading(false);
      setUser(null);
    });
    return () => setAuthFailureHandler(null);
  }, []);

  useEffect(() => {
    if (loading) return;
    const check = () => { if (!document.hidden) void refresh(); };
    window.addEventListener("focus", check);
    const channel = typeof BroadcastChannel === "function" ? new BroadcastChannel("ic-account") : null;
    channel?.postMessage(user?.id ?? null);
    if (channel) channel.onmessage = (event) => {
      if (event.data !== (user?.id ?? null)) void refresh();
    };
    return () => {
      channel?.close();
      window.removeEventListener("focus", check);
    };
  }, [loading, refresh, user?.id]);

  useEffect(() => {
    // Defer the initial fetch by a microtask: the request is asynchronous, and
    // keeping the state update out of the effect body avoids cascading renders.
    void Promise.resolve().then(refresh);
  }, [refresh]);

  return (
    <AuthContext.Provider value={{ user, loading, refresh, signOut }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
