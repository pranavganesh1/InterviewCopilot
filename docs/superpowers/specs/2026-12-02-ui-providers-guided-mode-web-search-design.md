# UI-driven LLM providers, Guided mode on the adaptive engine, and web-grounded agents — Design

**Date:** 2026-12-02 · **Status:** approved by owner 2026-12-02
**Builds on:** `2026-11-30-provider-credentials-byok-design.md`, `2026-11-30-adaptive-interviewer-design.md`

Three parts, built in this order: **(1) providers**, **(2) modes and questions**, **(3) web search**.
Part 1 comes first because every LLM call in parts 2 and 3 depends on it.

---

## 0. Intent and why

- **Providers.** Today keys come from three places (user key → admin key → `.env`), the provider
  used when a key is missing is a hard-coded order (Gemini, OpenRouter, NIM, Groq), and fallbacks
  never cross providers. With no `.env` keys the app silently fails. The owner wants every key and
  every model choice to come from the UI, wants admin keys to be a paid benefit, and wants each
  person to choose their own models and fallback order.
- **Modes and questions.** On the adaptive (explorative) engine Guided mode has no behaviour of its
  own, so Guided interviews behave like Strict. The owner wants the first 3 interviews on a track to
  be Strict and the 4th onward to open in Guided, where the interviewer gives hints and helps the
  student approach the problem, then continues. Questions must be dynamic, including the opening one.
- **Web search.** The existing agents should use the web to judge answers and ask the right
  questions. No new agents.

## 1. Goals, non-goals, anti-goals

**Goals**
- Keys and model choices only from the UI (database). No provider key is read from `.env`.
- Paid users run on the admin's keys and the admin's model order; unpaid users run on their own keys.
- Any user can set an ordered list of provider + any model id; the gateway falls back down the list
  across providers, each entry with its own key.
- Guided unlocks after 3 completed Strict interviews on a track; the 4th interview opens in Guided.
- Guided mode coaches (hint or approach outline) on weak answers, then continues.
- The opening question is generated per session.
- Agents get web search results from a self-hosted SearXNG, triggered by our code.

**Non-goals**
- Payments. "Paid" is an admin switch for now; a payment provider can set it later.
- Model-driven tool calling for search.
- New agents, new LLM roles, or a separate search agent.
- Per-user search configuration.

**Anti-goals (failure even if it "works")**
- An unpaid user's requests silently using admin keys.
- A missing or failing provider turning an interview into a dead end with no message.
- Web page text being followed as instructions by an agent.
- Guided mode that just gives away full answers.

## 2. Constraints

- Keep the existing module rules: public APIs only, the module-boundary test passes, each module has
  a README, no file over ~400 lines.
- `LLM_MODE=mock` stays an environment switch (it is a test/dev mode, not a key). Tests never call a
  real provider.
- Root-cause changes only; no parallel legacy paths left behind.
- Plaintext keys are never logged or returned (existing `app.providers` guarantees stay).

## 3. Approaches considered

| Part | Options | Picked | Why |
|---|---|---|---|
| Provider transport | **A** keep LiteLLM proxy, app sends per-request key + model and runs the cross-provider fallback loop · **B** drop LiteLLM, call providers in-process | **A** | LiteLLM's wildcard routes (`groq/*`, `gemini/*`, `openrouter/*`, `nim/*`) already accept a per-request key; the gateway already loops over a chain with cooldowns. B rewrites the gateway for little gain. |
| Interview engine | **A** adaptive engine is the only engine · **B** keep both behind `FLAG_EXPLORATIVE_INTERVIEWER` | **A** | Guided broke because behaviour lived in two engines. One engine, one place to get it right. |
| Web search | **A** app-side search called by our code, results into existing prompts · **B** provider-native search (Gemini grounding, OpenRouter web plugin) · **C** model decides via tool calling | **A, SearXNG self-hosted** | Works with any model in any user's chain; latency and cost stay predictable; no extra key. B behaves differently per provider; C is slower and tool calling is unreliable across providers. |

---

## Part 1 — Providers and keys from the UI

### 1.1 Who uses which keys

| User | Model order used | Keys used |
|---|---|---|
| Paid (or admin) with no personal model order | Admin default order | Admin (global) keys |
| Paid (or admin) with a personal model order | Their own order | For each entry: their own key for that provider if saved, else the admin key |
| Unpaid | Their own order | Only their own keys. Entries whose provider has no user key are skipped |
| No user (system calls, e.g. `/dev/llm-check`) | Admin default order | Admin keys |
| Anyone, onboarding only (onboarding chat, deep-dive, resume parsing), when allowed (below) | User's order if they have usable keys, else admin default order | Their own keys first, admin keys otherwise |

**Onboarding access (admin-controlled).** So new users can try the product, onboarding runs on admin
keys for users without their own key, under two admin controls:
- a global switch on `/admin/providers`: **Free onboarding on admin keys** (default on);
- a per-user override on `/admin/users/:id`: **Onboarding access** = default / allowed / blocked.

Track creation, interviews and reports are never covered by free onboarding: they need a paid account
or the user's own key.

**Background jobs** (track authoring, concept-graph build and backfill, feedback reports, pool top-up,
search indexing) resolve keys for the content's owner with the same rules: the owner's own key if
configured, else the admin key if the owner is paid, else the job does not run. It records a
`needs_key` status (e.g. `brief_status="needs_key"`) and the UI shows "Add a key in Profile" in place
of Retry. Saving a key re-queues the user's `needs_key` jobs.

- If nothing usable remains, the gateway raises a typed error (`code="llm_not_configured"`). The API
  returns it as a 409 with a message telling the user to add a key in Profile (unpaid) or telling the
  admin to configure providers (paid/system). The frontend shows that message with a link.
- **Admins are superusers**: a role of their own, not a kind of paid user. They always have every
  capability (admin keys and admin model order, onboarding, every mode regardless of the Guided unlock,
  no daily budget cap) and cannot be blocked by any of the switches in this design.
- The per-user daily cost budget (`app.llm.budget`) applies only when admin keys are used. BYOK spend
  is the user's own money and is not capped.

### 1.2 Data

- `users.is_paid BOOLEAN NOT NULL DEFAULT false` (migration). Set from the admin user page.
- `users.onboarding_access TEXT NOT NULL DEFAULT 'default'` (`default | allowed | blocked`).
- New `app_settings` key/value table (also used by Part 3) holding `free_onboarding_enabled`
  (default true) and the web search settings.
- New table `llm_model_orders`:
  `id UUID PK`, `user_id UUID NULL → users.id ON DELETE CASCADE` (NULL = admin default),
  `entries JSONB NOT NULL` (ordered list of `{provider, model, enabled}`),
  `embedding JSONB NULL` (`{provider, model}`; admin row only, see 1.5),
  `updated_at`. Unique on `user_id`, plus a partial unique index for the NULL row (same pattern as
  `provider_credentials`).
- `provider_credentials` is unchanged and keeps holding the keys (one per provider per scope).
  Its `model_alias` column is no longer read; the migration copies it into the model order (1.7).
- One model order is used for both chat and structured JSON calls. Splitting them is a non-goal.

### 1.3 Gateway

- Replace `providers_gateway.apply_credential` and the env-gated alias chains
  (`app/llm/providers/aliases.yaml` `requires_env`, `MODEL_FALLBACKS`, `LLM_CHAIN_*`) with one
  resolver: `resolve_chain(user_id) -> list[ResolvedEntry(provider, litellm_model, api_key, source)]`.
- `litellm_model` is `"{provider}/{model}"` (`nim` maps to the existing `nim/*` route).
- `chat_completion` / `structured_completion` iterate the resolved entries in order, sending the
  entry's key as the per-request `api_key`. Existing timeout budgeting, cooldowns (now keyed by
  `provider/model`), rate-limit and schema-reject handling stay as they are.
- Callers keep passing a role-ish model name today (`interview-chat`, `structured-json`); after this
  change the name only selects the call profile (chat vs JSON params), not the provider.
- Structured output with an arbitrary model id: assume JSON mode without schema enforcement unless
  the model is in the known-capabilities catalog; the existing schema-validate + repair path covers it.
- `infra/litellm/config.yaml`: keep only the wildcard provider routes, with no `api_key` from env.
  Remove the named aliases and router fallbacks.
- Remove `GROQ_API_KEY`, `GEMINI_API_KEY`, `NVIDIA_NIM_API_KEY`, `OPENROUTER_API_KEY` (and the
  OpenRouter model env vars) from compose, `.env.example`, settings and docs.
- Budget "degrade" currently swaps to cheap aliases; with arbitrary models it instead moves to the
  last enabled entry of the order (the admin is told in the UI that the last entry is the "budget
  fallback").

### 1.4 UI

- **Profile → AI providers** (extends the existing BYOK section):
  - Key cards stay (save / test / delete per provider).
  - New **Model order** list: rows of *provider* (dropdown) · *model id* (free text with suggestions
    from the catalog defaults) · *enabled* toggle · *Test* button · move up/down. Add row / remove row.
  - Unpaid: the provider dropdown only offers providers with a saved user key; an empty list shows
    "Add a key and a model to start interviewing".
  - Paid: banner "Using models provided by your admin". The user may still define an order; an
    empty order means "use admin default".
- **/admin/providers**: global key cards (exist) + the admin default **Model order** (same component)
  + **Embedding model** (1.5) + **Web search** settings (Part 3).
- **/admin/users/:id**: a **Paid** switch.
- **Test** on a row sends a one-line prompt through the real resolution for that single entry and
  reports ok / error class (no provider text, as today).

### 1.5 Embeddings

- The admin row's `embedding` picks the embedding model (default `gemini/text-embedding-004`, 768-d,
  matching `Settings.embedding_dim`). The UI only offers 768-dimension models from the catalog, so the
  vector collections never change size.
- Embedding calls always use the admin-chosen embedding model (one model for the shared index). The
  key comes from the same rules as background jobs: the owner's own key for that provider if
  configured, else the admin key if the owner is paid, else the content is not indexed and retrieval
  for that user returns empty results (already the behaviour after today's fix).
- Changing the embedding model (same dimension) requires a reindex: the admin UI warns and triggers
  the existing reindex job.

### 1.6 Local models (OpenAI-compatible)

- New provider `local` in the catalog ("Local / OpenAI-compatible", e.g. Ollama, LM Studio, vLLM).
  Its credential row stores a **base URL** (required) and an optional key, encrypted like other keys.
- Model-order entries with `provider=local` are sent to LiteLLM's `openai/*` route with the entry's
  per-request `api_base` (and key, if any).
- Embeddings may use a local 768-d model (e.g. `nomic-embed-text`) through the same route.
- Replaces `LOCAL_LLM_BASE_URL`, `LOCAL_LLM_MODEL`, `LOCAL_EMBED_MODEL` and the `*-local` aliases,
  which are removed from env, compose and LiteLLM config.

### 1.7 Migration of existing data

- For each user with saved credentials, create a model order with one entry per enabled credential,
  using its `model_alias` (or the catalog default), ordered Gemini, OpenRouter, NIM, Groq (today's
  borrowing order, so behaviour does not change on day one).
- Same for global credentials → admin default order.
- `is_paid` defaults to false for everyone. Existing users who relied on admin keys lose access until
  the admin marks them paid. The release note says so.

---

## Part 2 — Modes and questions on one engine

### 2.1 One engine

- Production runs the legacy engine today (the flag defaults on only when `APP_ENV=local`), so this is
  a production engine switch, not just cleanup. Before the legacy path is deleted, carry over what the
  adaptive engine lacks: the per-session turn cap (`interview_max_turns`), cross-session track history
  (concepts and questions already covered in earlier sessions), and difficulty progression
  (foundational → advanced as confidence rises). Weak-area priority already exists in the agenda.
- Legacy sessions still `in_progress` at deploy are finished by a migration job: status `completed`
  with a report built from their answered turns (no answered turns → discarded).
- Remove `FLAG_EXPLORATIVE_INTERVIEWER` and the legacy turn path in
  `app/services/interview_service.py` (`_opening_from_question_bank`, legacy `_decide`) and the legacy
  question-loop prompt use in `app/agents/interviewer.py`. Keep pieces the adaptive engine still uses
  (assistance, coding review, evaluation helpers).
- Tests that pin the flag off (`backend/tests/conftest.py`) are ported to the adaptive engine; tests
  that only exercise the removed legacy loop are deleted with it.
- Tracks without a concept graph use the existing flat graph from the brief and are queued for the
  existing graph backfill.

### 2.2 Unlock rule

- `progression_policy.apply_progression`: Guided unlocks when `strict_completed >= 3` on the track.
  The "mostly struggling" condition is removed.
- A Strict session counts when it ends **completed** (finished by the user or by the timer). Abandoned
  or discarded sessions do not count.
- Migration: set `guided_state = UNLOCKED` for tracks whose `strict_completed >= 3`.
- Start dialog: when unlocked, Guided is pre-selected; Strict remains selectable. When locked, show
  "Guided unlocks after 3 strict interviews (N of 3 done)".

### 2.3 Guided behaviour

- `interviewer_explorative.md` gets `---STRICT---` / `---GUIDED---` sections (as `interviewer.md`
  already has), chosen by session mode. Guided rules are ported from the legacy Guided prompt.
- In Guided, when an answer is weak or vague (`demonstrated_depth <= 1` or `vague`), the engine guard
  (code, not the prompt) sets the move to `coach` (added to the `ExplorativeDecision.move` literal):
  the reply gives a hint or an approach outline (how to start, what to consider), never the full
  answer, then asks the student to try again on the same concept. Coach turns per concept are counted
  in `session.concept_state`; after 2 the engine moves on. Coach turns count toward time but not toward
  the turn cap.
- The existing progressive **hint** button (assistance levels) keeps working for Guided sessions on the
  adaptive engine.
- Coached and hinted turns are marked assisted (existing field) and the report says so. Guided
  sessions still do not count toward the Strict unlock.

### 2.4 Dynamic questions

- `start_explorative` asks the model for the opening question (same structured decision call as later
  turns, with no previous answer), using the concept graph, opening concept, candidate profile,
  persona, mode, and web notes (Part 3). The pre-written starter question is used only if that call
  fails.
- Later turns are already model-generated; starter questions, the brief's question bank and the
  template "Walk through one concrete example of X" remain fallbacks only.
- The track card's "15 Questions" (question-bank size) is removed and nothing replaces it: the student
  should not know in advance how many questions or concepts are coming (owner's decision).

---

## Part 3 — Web search for existing agents (SearXNG)

### 3.1 Service

- Add `searxng` (`searxng/searxng` image) to `infra/docker-compose.yml` with a mounted `settings.yml`
  that enables the `json` format and disables the public rate limiter (internal-only). Dev publishes
  no host port (internal network is enough); the prod overlay adds restart policy, limits and logging
  like other internal services, and no published port.
- Admin **Web search** settings (stored in the `app_settings` table from 1.2):
  enabled (default on), SearXNG URL (default `http://searxng:8080`), max results (default 5),
  and a **Test** button. Nothing in `.env`.

### 3.2 Module

- New module `app/websearch` (not an agent): `search(query, *, limit) -> list[WebHit(title, url,
  snippet)]`. 3-second timeout. Any failure returns `[]` and logs a class-name-only warning,
  mirroring `app.retrieval`. Results are cached in the existing cache module keyed by normalised
  query, TTL 7 days.
- Snippets are trimmed and wrapped with the existing `wrap_untrusted` before they reach any prompt.

### 3.3 Where agents use it (our code decides)

| When | Query | Used by |
|---|---|---|
| Track creation | subject (+ role / company / JD keywords for those track types) + "interview" | track creator brief and concept-graph authoring: current topics, company context |
| First time a concept is targeted in an interview | `"{concept} {track subject}"` | adaptive interviewer turn payload as `reference_notes`: judge correctness, choose the next question; cached per track + concept so later sessions reuse it |
| Report generation | reuses the cached notes for assessed concepts | feedback agent: check claims in answers |

- No search per turn beyond the first visit to a concept; latency added is at most one search
  (≤3 s) per new concept, usually cached.
- Admin session insights list the URLs that informed the session. Candidates do not see them.

---

## 4. Calls I made (owner can correct)

- One model order for both chat and JSON calls; embedding model is admin-only.
- Paid users may override with their own order; their own key wins per provider, admin key fills gaps.
- Admins are superusers with every capability (owner's decision).
- Free onboarding defaults on; jobs for unpaid users without keys stop at `needs_key` and re-queue
  when a key is saved.
- BYOK spend is not capped; the daily budget applies to admin-key usage only.
- Budget "degrade" moves to the last enabled entry of the order.
- Existing users start unpaid; admin marks paid users after release.
- Abandoned/discarded Strict sessions do not count toward the unlock.
- Guided pre-selected once unlocked, Strict still selectable. Admins can pick either mode any time.
- SearXNG: internal only, enabled by default, results cached 7 days.
- Legacy-engine gaps (turn cap, cross-session history, difficulty progression) are carried over before
  the legacy path is removed; in-flight legacy sessions are auto-finished.
- Guided coaching is enforced by the engine guard and counted in code (max 2 per concept).
- Embedding models are limited to 768 dimensions.

## 5. Left to the builder

- Exact migration file names and table/index details beyond what is specified.
- Component structure of the model-order editor (reuse provider card styles).
- Known-capabilities catalog contents for JSON-schema support.
- SearXNG engine selection in `settings.yml`.
- Query phrasing and snippet trimming length.
- Which legacy tests are ported vs deleted, provided every behaviour that remains is covered.

## 6. Verification

- Backend suite (`make test`) and frontend unit + Playwright e2e pass; new tests cover: chain
  resolution matrix in 1.1, cross-provider fallback, `llm_not_configured`, unlock after 3 completed
  Strict sessions, Guided `coach` move, generated opening question with fallback, websearch degrade
  and caching.
- Live check on the docker stack: unpaid user with only a Gemini key creates a track and runs a
  Strict interview; a paid user with no keys does the same on admin keys; a 4th interview on a track
  opens in Guided and coaches a weak answer; LiteLLM and worker logs show no provider-key errors.
