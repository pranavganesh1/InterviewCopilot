import { API_BASE, api } from "../../lib/api";
import { CSRF_HEADER, ensureCsrfToken } from "../../lib/api/csrf";

function parseBlocks(buffer: string, onToken: (text: string) => void): {
  rest: string;
  final: unknown | null;
  saw: boolean;
} {
  const chunks = buffer.split("\n\n");
  const rest = chunks.pop() ?? "";
  let final: unknown | null = null;
  let saw = false;
  for (const block of chunks) {
    if (!block.trim()) continue;
    saw = true;
    let event = "";
    let data = "";
    for (const line of block.split("\n")) {
      if (line.startsWith("event:")) event = line.slice(6).trim();
      if (line.startsWith("data:")) data = line.slice(5).trim();
    }
    if (!data) continue;
    const payload = JSON.parse(data) as { t?: string };
    if (event === "token" && payload.t) onToken(payload.t);
    if (event === "final") final = JSON.parse(data);
    if (event === "error") throw new Error("stream_error");
  }
  return { rest, final, saw };
}

// The streaming flag is read once per page load, not before every turn: a
// per-turn /config/public round trip delayed each submit. A failed lookup is
// not cached, so the next turn retries it.
let streamingEnabled: Promise<boolean> | null = null;

function isStreamingEnabled(): Promise<boolean> {
  if (!streamingEnabled) {
    streamingEnabled = api<{ streaming: boolean }>("/config/public")
      .then((config) => Boolean(config.streaming))
      .catch(() => {
        streamingEnabled = null;
        return false;
      });
  }
  return streamingEnabled;
}

/** Use the stream when the public flag is on. Null means the caller should POST. */
export async function submitViaStream<T>(
  path: string,
  body: unknown,
  onToken: (text: string) => void,
): Promise<T | null> {
  if (!(await isStreamingEnabled())) return null;
  let response: Response;
  try {
    // Cookie-authenticated POST: echo the double-submit CSRF cookie like api().
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    const csrf = await ensureCsrfToken();
    if (csrf) headers[CSRF_HEADER] = csrf;
    response = await fetch(`${API_BASE}${path}`, {
      method: "POST",
      credentials: "include",
      headers,
      body: JSON.stringify(body),
    });
  } catch {
    return null;
  }
  if (!response.ok || !response.body) return null;
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let pending = "";
  let finalPayload: T | null = null;
  let saw = false;
  try {
    while (true) {
      const step = await reader.read();
      if (step.done) {
        if (pending.trim()) {
          const tail = parseBlocks(`${pending}\n\n`, onToken);
          if (tail.final) finalPayload = tail.final as T;
        }
        break;
      }
      saw = true;
      pending += decoder.decode(step.value, { stream: true });
      const parsed = parseBlocks(pending, onToken);
      pending = parsed.rest;
      if (parsed.final) finalPayload = parsed.final as T;
      saw = saw || parsed.saw;
    }
  } catch {
    if (!saw) return null;
    throw new Error("stream_error");
  }
  if (!saw || finalPayload == null) return null;
  return finalPayload;
}
