import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { clearStudySession } from "../features/conceptStudio/catalog/progress";
import { api, ApiError, type User } from "../lib/api";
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

const ACCOUNT_CHANNEL = "ic-account";

function isAuthFailure(err: unknown): boolean {
  return err instanceof ApiError && err.status === 401;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const generation = useRef(0);
  const userIdRef = useRef<string | null>(null);
  const channelRef = useRef<BroadcastChannel | null>(null);

  const broadcastAccount = useCallback((accountId: string | null) => {
    channelRef.current?.postMessage(accountId);
  }, []);

  const clearAccount = useCallback(
    (forceBroadcast: boolean) => {
      const hadUser = userIdRef.current !== null;
      generation.current++;
      clearStudySession();
      userIdRef.current = null;
      setLoading(false);
      setUser(null);
      if (forceBroadcast || hadUser) broadcastAccount(null);
    },
    [broadcastAccount],
  );

  const refresh = useCallback(async () => {
    const revision = ++generation.current;
    try {
      const identity = await api<User>("/auth/me", { cache: "no-store" });
      if (revision !== generation.current) return;
      const prevUserId = userIdRef.current;
      if (prevUserId && prevUserId !== identity.id) {
        clearStudySession();
      }
      userIdRef.current = identity.id;
      setUser(identity);
      if (prevUserId !== identity.id) {
        broadcastAccount(identity.id);
      }
    } catch (err) {
      if (revision !== generation.current) return;
      if (isAuthFailure(err)) {
        clearAccount(false);
      }
    } finally {
      if (revision === generation.current) setLoading(false);
    }
  }, [broadcastAccount, clearAccount]);

  const signOut = useCallback(async () => {
    try {
      await api("/auth/logout", { method: "POST" });
    } finally {
      clearAccount(true);
    }
  }, [clearAccount]);

  useEffect(() => {
    setAuthFailureHandler(() => {
      clearAccount(false);
    });
    return () => setAuthFailureHandler(null);
  }, [clearAccount]);

  useEffect(() => {
    const channel =
      typeof BroadcastChannel === "function"
        ? new BroadcastChannel(ACCOUNT_CHANNEL)
        : null;
    channelRef.current = channel;
    if (channel) {
      channel.onmessage = (event) => {
        if (
          (typeof event.data === "string" || event.data === null) &&
          event.data !== userIdRef.current
        ) {
          void refresh();
        }
      };
    }
    return () => {
      channel?.close();
      if (channelRef.current === channel) channelRef.current = null;
    };
  }, [refresh]);

  useEffect(() => {
    if (loading) return;
    const onFocus = () => {
      if (!document.hidden) void refresh();
    };
    const onVisibilityChange = () => {
      if (document.visibilityState === "visible") void refresh();
    };
    window.addEventListener("focus", onFocus);
    document.addEventListener("visibilitychange", onVisibilityChange);
    return () => {
      window.removeEventListener("focus", onFocus);
      document.removeEventListener("visibilitychange", onVisibilityChange);
    };
  }, [loading, refresh]);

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
