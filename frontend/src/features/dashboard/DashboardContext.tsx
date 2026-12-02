import { createContext, useContext, type ReactNode } from "react";
import { useDashboardActions } from "./useDashboardActions";
import { useDashboardQueries } from "./useDashboardQueries";

type DashboardModel = {
  a: ReturnType<typeof useDashboardActions>;
  d: ReturnType<typeof useDashboardQueries>;
};

const DashboardContext = createContext<DashboardModel | null>(null);

export function DashboardProvider({ children }: { children: ReactNode }) {
  const a = useDashboardActions();
  const d = useDashboardQueries({
    showDeleted: a.showDeleted,
    search: a.search,
    topicFilter: a.topicFilter,
    sortKey: a.sortKey,
  });
  return (
    <DashboardContext.Provider value={{ a, d }}>
      {children}
    </DashboardContext.Provider>
  );
}

export function useDashboard(): DashboardModel {
  const model = useContext(DashboardContext);
  if (!model) throw new Error("Dashboard context is missing");
  return model;
}
