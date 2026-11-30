import { useEffect, useRef, useState } from "react";
import { DEFAULT_DOC_TITLE, type ToastItem, type ToastKind } from "./helpers";

export function useOnboardingToasts() {
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const toastTimers = useRef<Map<string, number>>(new Map());
  const baseTitleRef = useRef(
    typeof document !== "undefined"
      ? document.title || DEFAULT_DOC_TITLE
      : DEFAULT_DOC_TITLE,
  );

  const pushToast = (
    kind: ToastKind,
    title: string,
    detail?: string,
    action?: { label: string; onAction: () => void },
  ) => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    const ms = kind === "error" ? 8000 : 5000;
    setToasts((prev) =>
      [
        ...prev,
        {
          id,
          kind,
          title,
          detail,
          actionLabel: action?.label,
          onAction: action?.onAction,
          ms,
        },
      ].slice(-3),
    );
    const timer = window.setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
      toastTimers.current.delete(id);
    }, ms);
    toastTimers.current.set(id, timer);
  };

  const dismissToast = (id: string) => {
    const t = toastTimers.current.get(id);
    if (t) window.clearTimeout(t);
    toastTimers.current.delete(id);
    setToasts((prev) => prev.filter((x) => x.id !== id));
  };

  useEffect(() => {
    const onOnline = () => pushToast("success", "Connection restored");
    const onOffline = () =>
      pushToast(
        "error",
        "Connection lost",
        "Messages may not send until you're back online.",
      );
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  useEffect(() => {
    const onVis = () => {
      if (document.visibilityState === "visible") {
        document.title = baseTitleRef.current;
      }
    };
    document.addEventListener("visibilitychange", onVis);
    return () => document.removeEventListener("visibilitychange", onVis);
  }, []);

  useEffect(() => {
    const timers = toastTimers.current;
    return () => {
      for (const timer of timers.values()) {
        window.clearTimeout(timer);
      }
      timers.clear();
    };
  }, []);

  return { toasts, pushToast, dismissToast, toastTimers, baseTitleRef };
}
