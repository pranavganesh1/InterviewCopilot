import { AUTH_ORIGIN } from "../lib/apiBase";

const JOURNEY = [
  {
    title: "Interview",
    detail: "A live question, one focus at a time.",
  },
  {
    title: "Assessment",
    detail: "Coverage recorded against the question asked.",
  },
  {
    title: "Practice",
    detail: "The next session returns to an open gap.",
  },
  {
    title: "Improvement",
    detail: "A later answer shows what changed.",
  },
] as const;

function BrandMark() {
  return (
    <svg viewBox="0 0 32 32" className="h-8 w-8 shrink-0" aria-hidden>
      <rect width="32" height="32" rx="8" fill="#166534" />
      <path d="M8 12.5h16M8 17h11" fill="none" stroke="#ffffff" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M8 21.5h7" fill="none" stroke="#FACC15" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

function GoogleMark() {
  return (
    <svg viewBox="0 0 48 48" className="h-[18px] w-[18px] shrink-0" aria-hidden>
      <path
        fill="#FFC107"
        d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.3 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 8 3.1l5.7-5.7C34.2 6.1 29.4 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.7-.4-3.5z"
      />
      <path
        fill="#FF3D00"
        d="M6.3 14.7l6.6 4.8C14.7 16 19 12 24 12c3.1 0 5.8 1.2 8 3.1l5.7-5.7C34.2 6.1 29.4 4 24 4 16.3 4 9.6 8.3 6.3 14.7z"
      />
      <path
        fill="#4CAF50"
        d="M24 44c5.2 0 10-2 13.6-5.2l-6.3-5.3C29.3 35.1 26.8 36 24 36c-5.3 0-9.7-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"
      />
      <path
        fill="#1976D2"
        d="M43.6 20.5H42V20H24v8h11.3c-1.1 3.1-3.5 5.5-6.6 6.8l6.3 5.3C38.2 37.1 44 32 44 24c0-1.3-.1-2.7-.4-3.5z"
      />
    </svg>
  );
}

function InterviewCard() {
  return (
    <div className="w-full border border-[#E5E7EB] bg-white px-4 py-3">
      <div className="h-1.5 w-24 bg-[#166534]" />
      <div className="mt-3 h-px w-full bg-[#E5E7EB]" />
      <div className="mt-2 h-px w-3/5 bg-[#E5E7EB]" />
      <div className="mt-3 h-1 w-8 bg-[#FACC15]" />
    </div>
  );
}

function AssessmentCard() {
  const bars = [
    { label: "Concept", width: "w-4/5", tone: "bg-[#166534]", delay: "signin-bar-1" },
    { label: "Evidence", width: "w-3/5", tone: "bg-[#166534]", delay: "signin-bar-2" },
    { label: "Depth", width: "w-2/5", tone: "bg-[#FACC15]", delay: "signin-bar-3" },
  ];
  return (
    <div className="w-full border border-[#E5E7EB] bg-white px-4 py-3">
      <ul className="space-y-2.5">
        {bars.map((bar) => (
          <li key={bar.label} className="grid grid-cols-[4.5rem_1fr] items-center gap-3">
            <span className="text-[11px] text-[#111111]">{bar.label}</span>
            <span className="block h-1 bg-[#F0FDF4]">
              <span className={`signin-bar block h-1 ${bar.width} ${bar.tone} ${bar.delay}`} />
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function PracticeCard() {
  return (
    <div className="w-full border border-[#E5E7EB] bg-white px-4 py-3">
      <div className="flex items-center gap-2.5">
        <span className="h-2 w-2 rounded-full border border-[#166534]" />
        <span className="h-px flex-1 bg-[#E5E7EB]" />
      </div>
      <div className="mt-3 flex items-center gap-2.5">
        <span className="h-2 w-2 rounded-full bg-[#FACC15]" />
        <span className="h-px w-2/3 bg-[#166534]" />
      </div>
    </div>
  );
}

function ImprovementCard() {
  return (
    <div className="w-full border border-[#E5E7EB] bg-white px-4 py-3">
      <svg viewBox="0 0 160 36" className="h-9 w-full" aria-hidden>
        <path d="M2 30 L40 26 L72 18 L104 16 L158 6" fill="none" stroke="#166534" strokeWidth="1.5" />
        <circle cx="158" cy="6" r="3" fill="#FACC15" />
      </svg>
    </div>
  );
}

const CARDS = [InterviewCard, AssessmentCard, PracticeCard, ImprovementCard];

function Journey({ compact }: { compact?: boolean }) {
  if (compact) {
    return (
      <div data-testid="signin-journey-compact" className="mt-14 lg:hidden">
        <p className="text-[11px] font-medium tracking-[0.14em] text-[#166534] uppercase">
          Preparation journey
        </p>
        <ol className="mt-4 space-y-3 border-l border-[#166534] pl-4">
          {JOURNEY.map((stage) => (
            <li key={stage.title} className="signin-stage text-sm font-medium text-[#111111]">
              {stage.title}
            </li>
          ))}
        </ol>
        <p className="mt-3 text-[11px] text-[#6b7280]">Illustration of the preparation journey.</p>
      </div>
    );
  }

  return (
    <div data-testid="signin-journey" className="relative mx-auto w-full max-w-md">
      <p className="text-[11px] font-medium tracking-[0.14em] text-[#166534] uppercase">
        Preparation journey
      </p>
      <div className="relative mt-8">
        <div className="signin-rail absolute top-3 bottom-3 left-[7px] w-px bg-[#166534]" aria-hidden />
        <ol className="space-y-6">
          {JOURNEY.map((stage, index) => {
            const Card = CARDS[index];
            return (
              <li key={stage.title} className="signin-stage relative pl-8">
                <span
                  className={`absolute top-1.5 left-0 h-[15px] w-[15px] rounded-full border border-[#166534] ${
                    index === 3 ? "bg-[#FACC15]" : "bg-white"
                  }`}
                  aria-hidden
                />
                <p className="text-sm font-medium text-[#111111]">{stage.title}</p>
                <p className="mt-1 text-[13px] leading-5 text-[#3f3f46]">{stage.detail}</p>
                <div className="mt-3 max-w-[280px]">
                  <Card />
                </div>
              </li>
            );
          })}
        </ol>
      </div>
      <p className="mt-8 text-[12px] text-[#6b7280]">Illustration of the preparation journey.</p>
    </div>
  );
}

export default function SignInPage() {
  const authError =
    typeof window !== "undefined" &&
    new URLSearchParams(window.location.search).get("auth_error") === "state";

  const start = () => {
    // Navigate to the API host directly (not via the Vite proxy) so the OAuth
    // state session cookie is set on the same host as the Google callback.
    window.location.href = `${AUTH_ORIGIN}/api/v1/auth/google/url`;
  };

  return (
    <div data-testid="signin-page" className="min-h-dvh bg-white text-[#111111]">
      <div className="mx-auto grid min-h-dvh lg:grid-cols-[minmax(0,1.05fr)_minmax(0,0.95fr)]">
        <section className="signin-enter flex flex-col justify-center px-6 py-12 sm:px-12 lg:px-16 xl:px-20">
          <div className="flex items-center gap-2.5">
            <BrandMark />
            <span className="text-[15px] font-semibold tracking-tight">InterviewCopilot</span>
          </div>
          <h1 className="mt-12 max-w-[12ch] text-[2.35rem] leading-[1.08] font-semibold tracking-[-0.035em] sm:mt-16 sm:text-5xl lg:text-[3.25rem]">
            Your next interview starts here.
          </h1>
          <p className="mt-5 max-w-sm text-base leading-7 text-[#3f3f46]">
            Prepare with confidence. Improve with evidence.
          </p>
          {authError && (
            <p className="mt-6 max-w-sm border border-[#FACC15] bg-[#FEFCE8] px-3 py-2 text-sm text-[#111111]">
              Sign-in was interrupted. Please try Continue with Google again.
            </p>
          )}
          <button
            type="button"
            onClick={start}
            className="signin-google mt-10 inline-flex h-12 w-full max-w-sm items-center justify-center gap-3 border border-[#E5E7EB] bg-white px-5 text-sm font-medium text-[#111111] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#166534]"
          >
            <GoogleMark />
            Continue with Google
          </button>
          <Journey compact />
        </section>
        <section className="hidden items-center border-l border-[#E5E7EB] bg-white px-10 py-16 lg:flex xl:px-16">
          <Journey />
        </section>
      </div>
    </div>
  );
}
