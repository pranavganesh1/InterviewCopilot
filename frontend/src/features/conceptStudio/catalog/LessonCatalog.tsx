import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../../../context/AuthContext";
import {
  LESSONS,
  domains,
  lessonById,
  publishedLessons,
  type Difficulty,
  type LessonRecord,
} from "../registry";
import { continueLessonId, isStudied, setStudyUser, studiedIds } from "./progress";

const DIFFICULTIES: Array<Difficulty | "all"> = ["all", "foundational", "intermediate", "advanced"];

const DOMAIN_BLURB: Record<string, string> = {
  "Operating systems": "Follow a program from the editor into the kernel and memory.",
  "Computer networks": "Trace a request from the browser to a distant server.",
  "Data structures": "See how everyday apps store and find information.",
  Database: "Open a query and watch pages, indexes, and transactions.",
  "Computer architecture": "Look inside the processor, caches, and memory path.",
  Cybersecurity: "Learn how boundaries stop unauthorized access.",
  "Machine learning": "Train and serve a model one concrete step at a time.",
  Cloud: "Scale an application across machines and regions.",
  "System design": "Design services people use every day.",
  "Software engineering": "Ship a change from commit to production.",
};

export default function LessonCatalog({ notice }: { notice?: string }) {
  const { user } = useAuth();
  const [domain, setDomain] = useState(domains()[0]);
  const [query, setQuery] = useState("");
  const [difficulty, setDifficulty] = useState<(typeof DIFFICULTIES)[number]>("all");
  const ready = publishedLessons();
  const studied = studiedIds();

  useEffect(() => {
    setStudyUser(user?.id ?? null);
  }, [user?.id]);

  const continueId = continueLessonId(ready.map((lesson) => lesson.id));
  const continueLesson = continueId ? lessonById(continueId) : undefined;

  const modules = useMemo(() => {
    const names = new Set(
      LESSONS.filter((lesson) => lesson.domain === domain).map((lesson) => lesson.module),
    );
    return [...names];
  }, [domain]);

  const visible = LESSONS.filter((lesson) => {
    if (lesson.domain !== domain) return false;
    if (difficulty !== "all" && lesson.difficulty !== difficulty) return false;
    const haystack = `${lesson.title} ${lesson.module}`.toLowerCase();
    return haystack.includes(query.trim().toLowerCase());
  });

  const domainReady = ready.filter((lesson) => lesson.domain === domain).length;
  const domainTotal = LESSONS.filter((lesson) => lesson.domain === domain).length;

  return (
    <div className="space-y-8 text-[#111111]" data-testid="concept-studio-catalog">
      <header className="space-y-4 border-b border-[#E5E7EB] pb-6">
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#166534]">Concept Studio</p>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="max-w-2xl space-y-2">
            <h1 className="text-4xl font-semibold tracking-tight">Learn how systems actually work</h1>
            <p className="text-base leading-7 text-[#44403c]">
              Start from a real activity — compiling code, opening a site, running a query — then open the
              machine step by step. {ready.length} lessons are ready. {LESSONS.length - ready.length} more are
              mapped in the catalog.
            </p>
          </div>
          {continueLesson && (
            <Link
              to={`/concept-studio/lessons/${continueLesson.id}`}
              className="rounded-md bg-[#166534] px-5 py-3 text-sm font-semibold text-white"
              data-testid="concept-studio-continue"
            >
              Continue · {continueLesson.title}
            </Link>
          )}
        </div>
        <div className="flex flex-wrap gap-6 text-sm">
          <p>
            <span className="font-semibold text-[#166534]">{ready.length}</span>
            <span className="text-[#78716c]"> ready</span>
          </p>
          <p>
            <span className="font-semibold text-[#111111]">{studied.length}</span>
            <span className="text-[#78716c]"> studied on this account</span>
          </p>
          <p>
            <span className="font-semibold text-[#111111]">{LESSONS.length - ready.length}</span>
            <span className="text-[#78716c]"> upcoming</span>
          </p>
        </div>
        {notice && <p className="text-sm font-medium text-[#111111]">{notice}</p>}
      </header>

      <div className="flex flex-wrap gap-2">
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search lessons"
          aria-label="Search lessons"
          data-testid="concept-studio-search"
          className="min-w-48 flex-1 rounded-md border border-[#E5E7EB] bg-white px-3 py-2.5 text-sm text-[#111111]"
        />
        <select
          aria-label="Difficulty"
          data-testid="concept-studio-difficulty"
          value={difficulty}
          onChange={(event) => setDifficulty(event.target.value as (typeof DIFFICULTIES)[number])}
          className="rounded-md border border-[#E5E7EB] bg-white px-3 py-2.5 text-sm text-[#111111]"
        >
          {DIFFICULTIES.map((item) => (
            <option key={item} value={item}>
              {item === "all" ? "All difficulties" : item}
            </option>
          ))}
        </select>
      </div>

      <div className="flex gap-2 overflow-x-auto pb-1" data-testid="concept-studio-domains">
        {domains().map((name) => {
          const count = publishedLessons().filter((lesson) => lesson.domain === name).length;
          return (
            <button
              key={name}
              type="button"
              onClick={() => setDomain(name)}
              className={`shrink-0 rounded-full border px-3 py-2 text-sm font-semibold ${
                name === domain
                  ? "border-[#166534] bg-[#166534] text-white"
                  : "border-[#E5E7EB] bg-white text-[#111111]"
              }`}
            >
              {name}
              <span className={`ml-2 text-xs font-medium ${name === domain ? "text-[#FACC15]" : "text-[#78716c]"}`}>
                {count}
              </span>
            </button>
          );
        })}
      </div>

      <section className="rounded-xl border border-[#E5E7EB] bg-[#F0FDF4] px-5 py-4">
        <h2 className="text-lg font-semibold text-[#166534]">{domain}</h2>
        <p className="mt-1 max-w-3xl text-sm leading-6 text-[#44403c]">
          {DOMAIN_BLURB[domain] ?? "Interactive lessons for this subject."}
        </p>
        <p className="mt-2 text-xs font-semibold uppercase tracking-[0.12em] text-[#166534]">
          {domainReady} ready · {domainTotal} in catalog
        </p>
      </section>

      <div className="space-y-8">
        {modules.map((module) => {
          const rows = visible.filter((lesson) => lesson.module === module);
          if (rows.length === 0) return null;
          return (
            <section key={module} className="space-y-3">
              <div className="flex items-baseline justify-between gap-3">
                <h2 className="text-base font-semibold text-[#111111]">{module}</h2>
                <p className="text-xs font-medium text-[#78716c]">
                  {rows.filter((lesson) => lesson.status === "published").length} ready
                </p>
              </div>
              <ul className="divide-y divide-[#E5E7EB] rounded-xl border border-[#E5E7EB] bg-white">
                {rows.map((lesson) => (
                  <li key={lesson.id}>
                    <LessonRow lesson={lesson} />
                  </li>
                ))}
              </ul>
            </section>
          );
        })}
      </div>
    </div>
  );
}

function LessonRow({ lesson }: { lesson: LessonRecord }) {
  const studied = lesson.status === "published" && isStudied(lesson.id);
  const meta = `${lesson.difficulty} · ${lesson.minutes} min`;
  if (lesson.status !== "published") {
    return (
      <div
        className="flex items-center justify-between gap-3 px-4 py-3.5"
        data-testid={`lesson-planned-${lesson.id}`}
      >
        <div>
          <p className="text-sm font-medium text-[#78716c]">{lesson.title}</p>
          <p className="text-xs text-[#a8a29e]">{meta}</p>
        </div>
        <span className="text-xs font-semibold uppercase tracking-[0.08em] text-[#a8a29e]">Upcoming</span>
      </div>
    );
  }
  return (
    <Link
      to={`/concept-studio/lessons/${lesson.id}`}
      className="flex items-center justify-between gap-3 px-4 py-3.5 hover:bg-[#F0FDF4]"
      data-testid={`lesson-link-${lesson.id}`}
    >
      <div>
        <p className="text-sm font-semibold text-[#111111]">{lesson.title}</p>
        <p className="text-xs text-[#78716c]">{meta}</p>
      </div>
      <span className="text-xs font-semibold text-[#166534]">{studied ? "Studied" : "Open"}</span>
    </Link>
  );
}
