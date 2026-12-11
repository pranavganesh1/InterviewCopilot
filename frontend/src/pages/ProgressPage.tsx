import ProgressWorkspace from "../features/dashboard/ProgressWorkspace";
import { DashboardProvider } from "../features/dashboard/DashboardContext";

export default function ProgressPage() {
  return (
    <DashboardProvider>
      <ProgressWorkspace />
    </DashboardProvider>
  );
}
