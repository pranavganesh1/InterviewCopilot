import DashboardOverview from "../features/dashboard/DashboardOverview";
import DashboardOverlays from "../features/dashboard/DashboardOverlays";
import DashboardTracks from "../features/dashboard/DashboardTracks";
import { DashboardProvider } from "../features/dashboard/DashboardContext";

export default function DashboardPage() {
  return (
    <DashboardProvider>
      <div className="space-y-6">
        <DashboardOverview />
        <DashboardTracks />
        <DashboardOverlays />
      </div>
    </DashboardProvider>
  );
}
