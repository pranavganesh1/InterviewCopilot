import { isLlmNotConfigured } from "../../components/llmNotConfigured";
import type { RefObject } from "react";
import { Link } from "react-router-dom";
import type { ApiError, ResumeSyncResult } from "../../lib/api";
import ResumeVaultManager from "../../components/ResumeVaultManager";
import { syncSummary } from "../../lib/resumeSync";
import { formatBytes } from "./helpers";

interface BarProps {
  uploadPending: boolean;
  dragOver: boolean;
  resumeFile: File | null;
  uploadData: ResumeSyncResult | undefined;
  uploadError: ApiError | null;
  uploadHints: string[] | undefined;
  finished: boolean;
  profilePercent: number;
  resumeInputRef: RefObject<HTMLInputElement | null>;
  onPick: (file: File | undefined | null) => void;
  onDragOver: (over: boolean) => void;
  onRetry: () => void;
}

export function ResumeUploadBar({
  uploadPending,
  dragOver,
  finished,
  profilePercent,
  resumeInputRef,
  onPick,
  onDragOver,
}: BarProps) {
  return (
    <div className="flex flex-wrap items-center gap-3">
      <div
        role="button"
        tabIndex={uploadPending ? -1 : 0}
        aria-disabled={uploadPending}
        aria-label="Upload resume PDF"
        data-testid="resume-upload-dropzone"
        onKeyDown={(event) => {
          if (uploadPending) return;
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            resumeInputRef.current?.click();
          }
        }}
        onClick={() => {
          if (!uploadPending) resumeInputRef.current?.click();
        }}
        onDragEnter={(event) => {
          event.preventDefault();
          if (!uploadPending) onDragOver(true);
        }}
        onDragOver={(event) => {
          event.preventDefault();
          if (!uploadPending) onDragOver(true);
        }}
        onDragLeave={() => onDragOver(false)}
        onDrop={(event) => {
          event.preventDefault();
          onDragOver(false);
          onPick(event.dataTransfer.files?.[0]);
        }}
        className={`inline-flex min-h-10 shrink-0 cursor-pointer items-center gap-2 rounded-xl border border-dashed px-3 py-2 text-left transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent ${uploadPending
          ? "cursor-not-allowed border-line bg-surface opacity-80"
          : dragOver
            ? "border-accent bg-accent-soft"
            : "border-line bg-surface hover:border-accent hover:bg-accent-soft/50"
          }`}
      >
        {uploadPending ? (
          <span className="inline-flex items-center gap-2 text-xs font-semibold text-ink">
            <span className="h-3.5 w-3.5 motion-safe:animate-spin rounded-full border-2 border-accent/30 border-t-accent" aria-hidden="true" />
            Extracting…
          </span>
        ) : (
          <>
            <svg viewBox="0 0 16 16" className="h-3.5 w-3.5 shrink-0 text-accent-fg" aria-hidden>
              <path
                d="M8 2.5v7M5.5 5.5 8 3l2.5 2.5M3.5 10.5v1.5A1.5 1.5 0 0 0 5 13.5h6a1.5 1.5 0 0 0 1.5-1.5v-1.5"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.4"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
            <span className="text-xs font-semibold text-ink">Upload Resume</span>
          </>
        )}
        <input
          ref={resumeInputRef}
          type="file"
          accept="application/pdf"
          className="hidden"
          disabled={uploadPending}
          onChange={(e) => {
            onPick(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
      </div>
      {!finished && (
        <div
          className="min-w-0 flex-1"
          data-testid="onboarding-progress"
          aria-label={`Profile ${profilePercent}% complete`}
        >
          <div className="mb-1 flex items-center justify-between gap-2">
            <span className="text-[11px] font-medium text-ink-soft">Onboarding progress</span>
            <span className="text-[11px] font-semibold text-accent-ink">{profilePercent}%</span>
          </div>
          <div className="h-1.5 overflow-hidden rounded-full bg-accent-soft">
            <div
              className="h-full rounded-full bg-accent transition-[width] duration-300 ease-out"
              style={{ width: `${profilePercent}%` }}
            />
          </div>
        </div>
      )}
    </div>
  );
}

export function ResumeUploadStatus({
  resumeFile,
  uploadData,
  uploadError,
  uploadHints,
  onRetry,
}: Omit<BarProps, "uploadPending" | "dragOver" | "finished" | "profilePercent" | "onPick" | "onDragOver" | "resumeInputRef">) {
  return (
    <>
      {resumeFile && (
        <p className="truncate text-[11px] text-ink-soft" title={resumeFile.name}>
          {resumeFile.name} · {formatBytes(resumeFile.size)}
        </p>
      )}
      {uploadData && (
        <p className="text-[11px] text-emerald-700" data-testid="resume-upload-success">
          {syncSummary(uploadData)}
          {uploadData.welcome_seeded ? " Your coach started the conversation." : ""}
        </p>
      )}
      {uploadError && (
        <div
          className="rounded-xl bg-red-50 px-3 py-2 text-[11px] text-red-700"
          data-testid="resume-upload-error"
          role="alert"
        >
          <p>{uploadError.message}</p>
          {isLlmNotConfigured(uploadError) && (
            <Link
              to="/profile#ai-providers"
              data-testid="resume-add-key"
              className="mt-1 inline-block font-semibold text-accent-ink underline"
            >
              Add a key in Profile
            </Link>
          )}
          {uploadHints && uploadHints.length > 0 && (
            <ul className="mt-1.5 list-disc space-y-0.5 pl-4 text-red-600/90">
              {uploadHints.map((hint) => (
                <li key={hint}>{hint}</li>
              ))}
            </ul>
          )}
          <button
            type="button"
            className="mt-1.5 font-semibold text-accent-ink underline-offset-2 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
            onClick={onRetry}
          >
            Try again
          </button>
        </div>
      )}
    </>
  );
}

export function ResumePanel({
  hasResumeSignal,
  resumeInputRef,
}: {
  hasResumeSignal: boolean;
  resumeInputRef: RefObject<HTMLInputElement | null>;
}) {
  return (
    <div className="space-y-3">
      <p className="text-xs text-ink-soft">
        {hasResumeSignal
          ? "Your Profile Vault is the source of truth. Re-uploads sync incrementally — they do not rebuild your profile from scratch."
          : "Use Upload Resume above to add a PDF — Chanakya builds your profile from it."}
      </p>
      <ResumeVaultManager onRequestUpload={() => resumeInputRef.current?.click()} />
      <Link
        to="/readiness"
        className="block rounded-2xl border border-accent/30 bg-gradient-to-br from-accent-soft to-surface p-3.5 shadow-sm transition hover:-translate-y-0.5 hover:border-accent/50 hover:shadow-card"
        data-testid="readiness-onboarding-card"
      >
        <h2 className="text-sm font-semibold text-accent-ink">
          Check how ready your resume is for interviews
        </h2>
        <p className="mt-1 text-xs leading-relaxed text-ink-soft">
          See which claims interviewers often ask about — without judging honesty.
        </p>
        <span className="mt-2 inline-flex text-[11px] font-semibold text-accent-fg">
          Open readiness review →
        </span>
      </Link>
    </div>
  );
}
