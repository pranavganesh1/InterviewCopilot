import DeleteTrackDialog from "../../components/DeleteTrackDialog";
import StartInterviewModal from "../../components/StartInterviewModal";
import { useDashboard } from "./DashboardContext";

export default function DashboardOverlays() {
  const { a } = useDashboard();

  return (
    <>
      <StartInterviewModal
        track={
          a.startTrack
            ? { id: a.startTrack.id, subject: a.startTrack.subject }
            : null
        }
        initialFocusWeak={a.startFocusWeak}
        initialDefenseMode={a.startDefenseMode}
        onClose={() => {
          a.setStartTrack(null);
          a.setStartFocusWeak(false);
          a.setStartDefenseMode(false);
        }}
      />
      {a.pendingDelete && (
        <DeleteTrackDialog
          track={a.pendingDelete.track}
          attempts={a.pendingDelete.attempts}
          reports={a.pendingDelete.reports}
          onCancel={a.closeDeleteDialog}
          onDeleted={() => a.onTrackDeleted(a.pendingDelete!.track)}
        />
      )}
      {a.toast && (
        <div
          role="status"
          className="fixed bottom-4 left-1/2 z-40 flex max-w-[calc(100%-2rem)] -translate-x-1/2 items-center gap-3 rounded-full bg-slate-900 px-4 py-2 text-sm text-white shadow-lg dark:ring-1 dark:ring-white/15"
        >
          Track deleted
          <button
            type="button"
            onClick={() => void a.undoDelete()}
            className="font-semibold text-white underline underline-offset-2"
          >
            Undo
          </button>
        </div>
      )}
    </>
  );
}
