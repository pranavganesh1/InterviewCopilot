import TrackTypePicker from "../../components/TrackTypePicker";
import {
  COMPANY_MAX,
  JD_MAX,
  ROLE_CHIPS,
  SUBJECT_MAX,
  TOPIC_CHIPS,
} from "./helpers";

export type TrackForm = {
  track_type: string;
  subject: string;
  company: string;
  jd_text: string;
};

type Touched = { subject: boolean; company: boolean; jd: boolean };

interface Props {
  form: TrackForm;
  subjectError: string;
  companyError: string;
  jdError: string;
  formReady: boolean;
  pending: boolean;
  errorMessage: string | null;
  onChange: (patch: Partial<TrackForm>) => void;
  onBlur: (field: keyof Touched) => void;
  onSubmit: () => void;
  onCancel: () => void;
}

export default function NewTrackForm({
  form,
  subjectError,
  companyError,
  jdError,
  formReady,
  pending,
  errorMessage,
  onChange,
  onBlur,
  onSubmit,
  onCancel,
}: Props) {
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit();
      }}
      className="min-w-0 space-y-5 rounded-lg border border-line bg-surface p-5 shadow-card sm:p-6"
    >
      <div>
        <h2 className="text-lg font-semibold text-ink">Create a new track</h2>
        <p className="mt-1 text-sm text-ink-soft">
          Choose a type, then name what you want to practice. Suggestions only fill the box.
        </p>
      </div>
      <TrackTypePicker
        value={form.track_type}
        onChange={(track_type) => onChange({ track_type })}
      />
      <div key={form.track_type} className="track-fields space-y-4">
        {form.track_type === "company_jd" && (
          <label className="block text-sm">
            <span className="font-medium text-ink-soft">Company</span>
            <input
              value={form.company}
              maxLength={COMPANY_MAX}
              onBlur={() => onBlur("company")}
              onChange={(e) => onChange({ company: e.target.value })}
              placeholder="Acme Corp"
              aria-invalid={companyError ? true : undefined}
              className="mt-1.5 min-h-11 w-full rounded-md border border-line px-3 py-2.5 outline-none focus:border-accent focus:ring-2 focus:ring-accent/20 focus-visible:outline-none"
            />
            {companyError && <p className="mt-1 text-sm text-red-600">{companyError}</p>}
          </label>
        )}
        <div>
          <label className="block text-sm" htmlFor="track-subject">
            <span className="font-medium text-ink-soft">
              {form.track_type === "topic" ? "Subject" : "Role"}
            </span>
            <input
              id="track-subject"
              value={form.subject}
              maxLength={SUBJECT_MAX}
              onBlur={() => onBlur("subject")}
              onChange={(e) => onChange({ subject: e.target.value })}
              placeholder={
                form.track_type === "topic"
                  ? "Data Structures & Algorithms"
                  : "Backend Intern"
              }
              aria-invalid={subjectError ? true : undefined}
              aria-describedby={subjectError ? "track-subject-error" : undefined}
              className="mt-1.5 min-h-11 w-full rounded-md border border-line px-3 py-2.5 outline-none focus:border-accent focus:ring-2 focus:ring-accent/20 focus-visible:outline-none"
            />
          </label>
          {subjectError && (
            <p id="track-subject-error" className="mt-1 text-sm text-red-600">
              {subjectError}
            </p>
          )}
          <div className="mt-3 flex flex-wrap gap-2">
            {(form.track_type === "role" ? ROLE_CHIPS : form.track_type === "topic" ? TOPIC_CHIPS : []).map(
              (chip) => (
                <button
                  key={chip}
                  type="button"
                  onClick={() => onChange({ subject: chip })}
                  className="min-h-11 rounded-full border border-line bg-accent-soft px-3 text-sm font-medium text-accent-ink hover:border-accent/40 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
                >
                  {chip}
                </button>
              ),
            )}
          </div>
        </div>
        {form.track_type === "company_jd" && (
          <label className="block text-sm">
            <span className="font-medium text-ink-soft">Job description</span>
            <textarea
              required
              value={form.jd_text}
              maxLength={JD_MAX}
              rows={6}
              onBlur={() => onBlur("jd")}
              onChange={(e) => onChange({ jd_text: e.target.value })}
              placeholder="Paste the job description here."
              aria-invalid={jdError ? true : undefined}
              aria-describedby={jdError ? "track-jd-error" : "track-jd-count"}
              className="mt-1.5 w-full rounded-md border border-line px-3 py-2.5 outline-none focus:border-accent focus:ring-2 focus:ring-accent/20 focus-visible:outline-none"
            />
            <span id="track-jd-count" className="mt-1 block text-right text-xs text-ink-soft">
              {form.jd_text.length.toLocaleString()} / {JD_MAX.toLocaleString()}
            </span>
            {jdError && (
              <p id="track-jd-error" className="mt-1 text-sm text-red-600">
                {jdError}
              </p>
            )}
          </label>
        )}
      </div>
      {errorMessage && (
        <p role="alert" className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
          {errorMessage}
        </p>
      )}
      <div className="flex flex-col gap-2 sm:flex-row sm:justify-end">
        <button
          type="button"
          onClick={onCancel}
          className="min-h-11 w-full rounded-md border border-line bg-surface px-4 text-sm font-semibold text-ink-soft hover:bg-page focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent sm:w-auto"
        >
          Cancel
        </button>
        <button
          type="submit"
          disabled={!formReady || pending}
          className="inline-flex min-h-11 w-full items-center justify-center gap-2 rounded-md bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:opacity-50 sm:w-auto"
        >
          {pending && (
            <svg viewBox="0 0 24 24" className="h-4 w-4 motion-reduce:animate-none animate-spin" fill="none" aria-hidden="true">
              <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="3" opacity="0.25" />
              <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
            </svg>
          )}
          Create track
        </button>
      </div>
    </form>
  );
}
