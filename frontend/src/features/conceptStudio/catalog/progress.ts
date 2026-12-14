const LEGACY_KEY = "ic.conceptStudio.studied";
const PREFIX = "ic.conceptStudio.studied.";

let currentUserId: string | null = null;

function keyFor(userId: string | null): string | null {
  if (!userId) return null;
  return `${PREFIX}${userId}`;
}

function readList(key: string): string[] {
  try {
    const raw = localStorage.getItem(key);
    const parsed = raw ? (JSON.parse(raw) as unknown) : [];
    return Array.isArray(parsed) ? parsed.filter((id) => typeof id === "string") : [];
  } catch {
    return [];
  }
}

/** Bind study progress to the signed-in account. Migrates the legacy shared key once. */
export function setStudyUser(userId: string | null): void {
  currentUserId = userId;
  if (!userId) return;
  const scoped = keyFor(userId);
  if (!scoped) return;
  const existing = readList(scoped);
  if (existing.length > 0) return;
  const legacy = readList(LEGACY_KEY);
  if (legacy.length === 0) return;
  localStorage.setItem(scoped, JSON.stringify(legacy));
  localStorage.removeItem(LEGACY_KEY);
}

/** Drop the active study-user binding so the next account cannot see this list. */
export function clearStudySession(): void {
  currentUserId = null;
}

export function studiedIds(): string[] {
  const key = keyFor(currentUserId);
  if (!key) return [];
  return readList(key);
}

export function isStudied(id: string): boolean {
  return studiedIds().includes(id);
}

export function markStudied(id: string): void {
  const key = keyFor(currentUserId);
  if (!key) return;
  const next = new Set(studiedIds());
  next.add(id);
  localStorage.setItem(key, JSON.stringify([...next]));
}

/** First published lesson that is not yet marked studied, for Continue Learning. */
export function continueLessonId(publishedIds: string[]): string | null {
  const done = new Set(studiedIds());
  return publishedIds.find((id) => !done.has(id)) ?? publishedIds[0] ?? null;
}
