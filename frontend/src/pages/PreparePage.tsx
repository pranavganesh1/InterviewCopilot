import PrepareWorkspace from "../features/dashboard/PrepareWorkspace";
import { DashboardProvider } from "../features/dashboard/DashboardContext";
import DashboardOverlays from "../features/dashboard/DashboardOverlays";

export default function PreparePage() {
  return (
    <DashboardProvider>
      <PrepareWorkspace />
      <DashboardOverlays />
    </DashboardProvider>
  );
}
