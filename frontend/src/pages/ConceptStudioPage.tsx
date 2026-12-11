const CAPABILITIES = [
  "AI-generated personalized courses",
  "Interactive visual storytelling",
  "Real-time animations and simulations",
  "Learn any topic across multiple domains",
  "Adaptive learning and knowledge assessments",
  "Integrated interview preparation",
];

export default function ConceptStudioPage() {
  return (
    <article className="mx-auto w-full max-w-5xl space-y-10 pb-12">
      <header className="max-w-3xl space-y-5">
        <div className="flex flex-wrap items-center gap-3">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-accent-fg">
            Concept Studio
          </p>
          <span
            className="inline-flex items-center gap-2 rounded-full border border-line bg-surface px-2.5 py-1 text-xs font-medium text-ink-soft"
            data-testid="concept-studio-status"
          >
            <span className="h-1.5 w-1.5 rounded-full bg-ink-faint" aria-hidden="true" />
            Coming Soon
          </span>
        </div>
        <h1 className="text-3xl font-semibold leading-tight tracking-tight text-ink sm:text-4xl">
          Understand anything. Visually.
        </h1>
        <p className="max-w-2xl text-base leading-7 text-ink-soft sm:text-lg">
          A new way to learn through AI-generated interactive courses, animated
          simulations, real-world scenarios, and step-by-step visual explanations
          — personalized to any topic you want to explore.
        </p>
      </header>

      <section className="max-w-4xl border-y border-line py-6 sm:py-8">
        <h2 className="mb-5 text-sm font-semibold text-ink">What’s coming</h2>
        <ul className="grid gap-x-12 sm:grid-cols-2">
          {CAPABILITIES.map((capability, index) => (
            <li
              key={capability}
              className="flex min-h-14 items-center gap-4 border-t border-line py-3 text-sm text-ink sm:min-h-16"
              data-testid="concept-studio-capability"
            >
              <span
                className="w-6 shrink-0 font-mono text-xs tabular-nums text-ink-faint"
                aria-hidden="true"
              >
                {String(index + 1).padStart(2, "0")}
              </span>
              <span>{capability}</span>
            </li>
          ))}
        </ul>
      </section>
    </article>
  );
}
