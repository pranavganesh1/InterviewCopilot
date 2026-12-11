import DashboardOverlays from "../features/dashboard/DashboardOverlays";
import OverviewWorkspace from "../features/dashboard/OverviewWorkspace";
import { DashboardProvider } from "../features/dashboard/DashboardContext";
import { Navigate, useLocation } from "react-router-dom";

export default function DashboardPage() {
  const { hash } = useLocation();
  if (hash === "#tracks") return <Navigate to="/tracks" replace />;
  return (
    <DashboardProvider>
      <OverviewWorkspace />
      <DashboardOverlays />
    </DashboardProvider>
  );
}
