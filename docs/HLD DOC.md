# InterviewCopilot — High-Level Design

**Document type:** High-Level Design (HLD)
**Product:** InterviewCopilot — AI interview preparation, simulation, and coaching platform
**Version:** 1.0
**Date:** 30 November 2026
**Status:** Current-state architecture (grounded in the repository at `main`)
**Audience:** Engineers, reviewers, maintainers, and technical stakeholders

> **How to read this document.** Sections 1–3 explain *what the product is for* and *how the
> architecture serves those goals*. Sections 4–12 describe the system from the outside in.
> Sections 13–19 cover cross-cutting concerns, operations, and trade-offs. Every diagram is
> Mermaid and renders on GitHub, GitLab, and most Markdown viewers. File paths point at the
> implementation so claims can be verified.

---

## Table of contents

1. [Executive summary](#1-executive-summary)
2. [Product goals and how the system achieves them](#2-product-goals-and-how-the-system-achieves-them)
3. [Users and end-to-end journey](#3-users-and-end-to-end-journey)
4. [System context](#4-system-context)
5. [Container view](#5-container-view)
6. [Backend architecture](#6-backend-architecture)
7. [Frontend architecture](#7-frontend-architecture)
8. [Data architecture](#8-data-architecture)
9. [Workflow: onboarding, vault, and resume](#9-workflow-onboarding-vault-and-resume)
10. [Workflow: tracks and brief authoring](#10-workflow-tracks-and-brief-authoring)
11. [Workflow: the interview session](#11-workflow-the-interview-session)
12. [Workflow: feedback, reports, and progression](#12-workflow-feedback-reports-and-progression)
13. [LLM gateway and structured output](#13-llm-gateway-and-structured-output)
14. [Security, privacy, and trust boundaries](#14-security-privacy-and-trust-boundaries)
15. [Deployment and operations](#15-deployment-and-operations)
16. [Scalability, failure modes, and recovery](#16-scalability-failure-modes-and-recovery)
17. [Testing and quality strategy](#17-testing-and-quality-strategy)
18. [Key design decisions and trade-offs](#18-key-design-decisions-and-trade-offs)
19. [Known limitations and future work](#19-known-limitations-and-future-work)
20. [Appendix](#20-appendix)

---

## 1. Executive summary

InterviewCopilot turns interview preparation from passive study into a **personalized,
conversational simulation loop**:

1. **Understand the candidate.** The candidate uploads a resume and/or talks to an onboarding
   coach. The system extracts structured claims — education, projects, internships, skills — into
   a persistent *vault*.
2. **Build a preparation track.** From a topic, a target role, or a company + job description, an
   authoring worker produces an *interview brief*: competencies, question areas, rubrics, a
   question bank, and a preparation plan.
3. **Run a realistic interview.** A timed session asks one question at a time, evaluates each
   answer, adapts difficulty, follows up with probes, and optionally provides Socratic assistance.
4. **Assess honestly.** After the session, an asynchronous worker produces an evidence-based
   report: per-question coverage, competency assessments with confidence, strengths, gaps, and
   recommendations.
5. **Close the loop.** Reports feed per-track weakness aggregation, progression state, resume
   readiness audits, and career intelligence — which in turn shape the next track and the next
   interview.

Architecturally, the product is a **modular monolith** (FastAPI) with two background workers in a
single worker process, backed by **four purpose-built stores**: PostgreSQL for durable domain
state, MongoDB for conversational and analytical documents, SeaweedFS (S3) for resume files, and
NATS JetStream for asynchronous jobs. All model access flows through a **LiteLLM proxy** with
provider fallbacks and per-model cooldowns, so free-tier rate limits degrade gracefully instead of
breaking the product.

| At a glance | |
|---|---|
| **Frontend** | React 19, TypeScript, Vite 8, Tailwind CSS v4, TanStack Query v5, Monaco Editor, React Router 7 |
| **Backend** | Python 3.13, FastAPI, SQLAlchemy 2 (async), asyncpg, Motor, boto3, nats-py, LangGraph |
| **Stores** | PostgreSQL 16, MongoDB 7, Qdrant, SeaweedFS S3, NATS 2 JetStream |
| **AI** | LiteLLM proxy, OpenRouter, or a local OpenAI-compatible server. `LLM_MODE=mock` keeps tests and smoke off the network |
| **Auth** | Google OAuth 2.0 + backend-issued JWT in HttpOnly cookies |
| **Deployment** | 8 containers orchestrated by Docker Compose; Nginx serves the SPA and proxies `/api` |
| **Tests** | Pytest backend suite and Playwright end-to-end browser tests. `make counts` prints the live totals |

The design deliberately keeps **policy in code, judgement in models**. The LLM proposes questions
and evaluations; deterministic services enforce turn caps, deadlines, guided-mode locks, duplicate
question checks, evidence grounding, and idempotency. This is the central architectural idea: the
product can be conversational without becoming unpredictable or unaccountable.

---

## 2. Product goals and how the system achieves them

### 2.1 Goals

| ID | Goal | Why it matters |
|----|------|----------------|
| **G1** | Ground every interview in the candidate's real background | Generic question lists do not expose the claims a candidate will actually be asked to defend. |
| **G2** | Simulate the pressure and shape of a real interview | Time limits, one-question-at-a-time flow, follow-ups, and coding rounds change performance. |
| **G3** | Ask distinct, relevant, non-repetitive questions | Repeating the same question destroys the illusion and wastes the session. |
| **G4** | Produce honest, evidence-based assessment | Flattery is useless; invented criticism is harmful. Every judgement must cite the transcript. |
| **G5** | Offer support without collapsing the challenge | Candidates need hints when stuck, but only after demonstrating they can work unaided. |
| **G6** | Turn assessment into the next action | A score alone does not improve anyone; weaknesses must drive the next track and session. |
| **G7** | Work beyond computer science | The platform targets engineering, science, medical, business, humanities, and other disciplines. |
| **G8** | Stay usable on constrained, free-tier LLM capacity | Retries, fallbacks, and async work are product requirements, not optimizations. |
| **G9** | Protect candidate data and keep the candidate in control | Resumes and interview transcripts are sensitive; the candidate must be able to inspect and delete them. |

### 2.2 How the architecture delivers each goal

| Goal | Product behaviour | Architectural mechanism | Where it lives |
|------|-------------------|-------------------------|----------------|
| G1 | Questions reference the candidate's projects and claims; a "project defense" mode cross-examines them | Vault items (JSONB) → candidate intelligence snapshot → authoring payload and per-session question plan | `services/vault_service.py`, `services/candidate_intelligence.py`, `agents/track_creator.py`, `services/probe.py` |
| G2 | Timed sessions, one question per turn, adaptive follow-ups, integrated code editor | Session deadline enforced server-side; turn records store question, answer, evaluation, assistance history | `services/interview_service.py`, `models/interview.py`, `frontend/src/components/CodingWorkspace.tsx` |
| G3 | Each turn targets a planned objective; duplicates are rejected | Per-session `question_plan`; seeded bank selection; fingerprint-based dedupe; local policy rewrites | `agents/question_plan.py`, `agents/session_pool.py`, `agents/question_dedupe.py`, `agents/interviewer.py` |
| G4 | Reports say what was demonstrated, what was missed, and what was never assessed | Evidence extraction → assessment; coverage labels include `NOT_ASSESSED`; low-confidence guards; saved per-turn evaluations as fallback | `agents/feedback_agent.py`, `services/feedback_service.py` |
| G5 | Guided mode unlocks after three strict sessions; hints escalate in defined steps | `ProgressionState` policy in code; assistance levels capped by question type | `services/progression_policy.py`, `agents/assistance.py` |
| G6 | Dashboard shows weak areas and recommends the next track; readiness audit flags resume claims | Weakness aggregation over answered turns; career intelligence composition; recommendations and roadmap builders | `services/weakness.py`, `services/career_intelligence.py`, `services/readiness.py` |
| G7 | Domain profile controls question types; non-programming disciplines never receive DSA by accident | `domain_profile` authored with the brief; question-type allowlists; discipline-aware fallbacks and verification | `agents/track_creator.py`, `agents/question_quality.py`, `agents/interviewer.py` |
| G8 | A rate-limited provider does not surface as a product failure | LiteLLM fallbacks, per-model cooldown windows, retry-after mapping, async report authoring, catch-up healing | `gateway/llm.py`, `gateway/structured.py`, `workers/feedback_worker.py` |
| G9 | Candidate can inspect profile, resume, sessions, and reports; archive tracks and delete vault items | Ownership checks on every query; soft-delete for tracks; cascading deletes on user removal; no raw resume text in logs; admin gated by allowlist | `api/deps.py`, `api/v1/*`, `core/logging.py` |

### 2.3 Non-goals (current scope)

- **No live voice or video interview.** The interview is text-first, with a code editor.
- **No code execution.** Coding answers are reviewed statically; the platform never runs candidate code.
- **No recruiter marketplace or job applications.** The product prepares the candidate; it does not place them.
- **No multi-tenant organizations.** Accounts are individual candidates; admins are operators.
- **No model training.** Candidate data is used as prompt context, not to fine-tune models.

---

## 3. Users and end-to-end journey

### 3.1 Personas

| Persona | Primary need | What they use |
|---------|--------------|---------------|
| **Student / fresh graduate** | Convert coursework and projects into interview-ready narratives | Onboarding coach, vault, readiness audit, topic and role tracks |
| **Career switcher** | Validate transferable experience against a target role | Role tracks, JD-based tracks, guided mode, reports |
| **Final-year candidate targeting a company** | Practise against a specific job description | Company + JD track, strict mode with timer, project defense |
| **Administrator / operator** | Monitor usage, cost, and platform health | Admin overview, per-user detail, `/healthz`, `/readyz`, LLM logs |
| **Maintainer** | Extend agents and policies safely | Modular services, LangGraph entry points, deterministic policy layer, test suites |

### 3.2 The improvement loop

```mermaid
flowchart LR
    A["Sign in with Google"] --> B["Onboarding coach<br/>+ resume upload"]
    B --> C["Vault<br/>structured claims"]
    C --> D["Readiness audit<br/>claim risk"]
    C --> E["Create track<br/>topic / role / company+JD"]
    E --> F["Brief authoring<br/>async worker"]
    F --> G["Interview session<br/>strict or guided"]
    G --> H["Feedback report<br/>async worker"]
    H --> I["Weaknesses<br/>+ progression"]
    I --> J["Next track<br/>and next session"]
    J --> E
    H --> K["Career intelligence<br/>readiness, gaps, roadmap"]
    K --> E
```

The loop is the product. Every artifact — vault item, brief, turn, report, weakness — is stored so
the next cycle starts better informed than the last.

### 3.3 Journey detail

```mermaid
sequenceDiagram
    autonumber
    actor C as Candidate
    participant UI as React SPA
    participant API as FastAPI
    participant G as Google Identity
    participant W as Worker
    participant LLM as LLM gateway

    C->>UI: Sign in with Google
    UI->>API: GET /auth/google/url
    API-->>UI: authorization URL + state
    UI->>G: redirect and consent
    G->>API: callback with authorization code
    API-->>UI: redirect + HttpOnly cookies

    C->>UI: Upload resume / chat with coach
    UI->>API: POST /vault/resume or /onboarding/chat
    API->>LLM: extract structured claims
    LLM-->>API: items + clarifications
    API-->>UI: vault updated, review ready

    C->>UI: Create a track
    UI->>API: POST /tracks
    API-->>UI: track with brief_status=authoring
    API->>W: publish track-authoring.jobs
    W->>LLM: author brief + bank
    W->>API: brief stored, status=ready (shared DB)
    UI->>API: poll GET /tracks (authoring -> ready)

    C->>UI: Start interview
    UI->>API: POST /tracks/{id}/sessions
    API-->>UI: session + first question
    loop each turn
        C->>UI: answer (text or code)
        UI->>API: POST /sessions/{id}/turns
        API->>LLM: evaluate + next question
        LLM-->>API: decision
        API-->>UI: evaluation + next question
    end
    C->>UI: Finish
    UI->>API: POST /sessions/{id}/complete
    API->>W: publish feedback.jobs
    W->>LLM: evidence -> report
    W->>API: report stored
    UI->>API: poll GET /sessions/{id}/report
    API-->>UI: report ready
```

---

## 4. System context

At the system boundary there are two human roles — candidate and administrator — plus Google as
the identity provider and the LLM providers as the only external AI capability. Object storage and
messaging run inside the platform's deployment boundary; they appear in the container view rather
than here.

```mermaid
flowchart LR
    candidate(["Candidate"])
    admin(["Administrator"])

    subgraph platform["InterviewCopilot"]
        spa["Web app<br/>React 19 SPA"]
        api["Backend API<br/>FastAPI"]
        worker["Async workers<br/>feedback + authoring"]
    end

    google["Google Identity<br/>OAuth 2.0"]
    groq["LLM provider<br/>first in the caller's model order"]
    gemini["LLM provider<br/>next in the order"]

    candidate -->|"HTTPS"| spa
    admin -->|"HTTPS"| spa
    spa -->|"REST /api/v1<br/>HttpOnly cookies"| api
    api <-->|"authorization code flow"| google
    api -->|"publish jobs"| worker
    api -->|"OpenAI-compatible chat"| groq
    worker -->|"authoring + reports"| groq
    api -.->|"fallback"| gemini
    worker -.->|"fallback"| gemini
```

**Boundary rules**

- The SPA never talks to a database, NATS, S3, or an LLM provider directly.
- The backend is the only component that holds provider keys.
- The worker shares the same image and codebase as the API but runs a different entry point; it
  owns no HTTP surface.
- Google is the only identity provider in the current release; the JWT is issued by the backend,
  not by Google.

---

## 5. Container view

```mermaid
flowchart TB
    subgraph client["Client tier"]
        browser["Browser<br/>React SPA + Monaco"]
    end

    subgraph edge["Edge tier"]
        nginx["Nginx<br/>static files + /api proxy"]
    end

    subgraph app["Application tier"]
        api["backend-api<br/>FastAPI / Uvicorn"]
        worker["backend-worker<br/>NATS consumers<br/>catch-up scheduler"]
        litellm["LiteLLM proxy<br/>wildcard routes"]
    end

    subgraph state["Stateful tier"]
        pg[("PostgreSQL 16<br/>users, vault, tracks,<br/>sessions, reports")]
        mongo[("MongoDB 7<br/>conversations, logs,<br/>readiness cache")]
        s3[("SeaweedFS<br/>S3 resume bucket")]
        nats[("NATS JetStream<br/>FEEDBACK + AUTHORING")]
    end

    groq["Provider (first in order)"]
    gemini["Provider (next in order)"]

    browser -->|"HTTP :8080"| nginx
    nginx -->|"/api/*"| api
    api --> pg
    api --> mongo
    api --> s3
    api -->|"publish"| nats
    nats -->|"consume"| worker
    worker --> pg
    worker --> mongo
    worker --> litellm
    api --> litellm
    litellm --> groq
    litellm -.->|"fallback"| gemini
```

### 5.1 Container responsibilities

| Container | Responsibility | Owns | Does not own |
|-----------|----------------|------|--------------|
| `frontend` (Nginx) | Serve the built SPA, reverse-proxy `/api/`, SPA fallback routing | Static assets, proxy config | Business logic, auth |
| `backend-api` | HTTP API, authentication, validation, orchestration, synchronous LLM turns | Request lifecycle, policy enforcement | Long-running report authoring |
| `backend-worker` | Consume `feedback.jobs` and `track-authoring.jobs`, periodic catch-up for missing reports and stuck tracks | Async jobs, retries, idempotent writes | HTTP surface |
| `litellm` | OpenAI-compatible proxy with wildcard provider routes | Routing only; keys arrive per request from the gateway | Provider credentials, model order, fallback, prompt construction, schema validation |
| `postgres` | Durable relational domain state | Users, vault, tracks, briefs, sessions, turns, reports, progression | Chat transcripts |
| `mongo` | Document state and analytics | Onboarding conversations, coach context, LLM call logs, readiness cache | Authoritative interview state |
| `seaweedfs` | S3-compatible object storage | Resume PDFs | Parsed text |
| `nats` | Durable job queue | Feedback, authoring, and graph-backfill streams | Business state |
| `qdrant` | Vector search for vault and concept retrieval | Collections `vault_items` and `concepts` | Source of truth for sessions |
| `migrate` | One-shot Alembic upgrade before the API serves traffic | Schema version | Request handling |

The worker process is one image with a role: `all`, `feedback`, `authoring`, `analytics`, `healer`, or `evals`. `evals` runs only when `EVALS_NIGHTLY=true`.

### 5.2 Why this decomposition

- **API and worker share one codebase but not one process.** Report authoring can take tens of
  seconds and must not hold an HTTP connection. The worker is horizontally scalable without
  changing the API.
- **LiteLLM is a separate container, not a library.** Provider keys and routing live in one place;
  the application speaks one OpenAI-compatible protocol; swapping a provider is a config change.
- **Four stores, each with one job.** PostgreSQL is the source of truth for anything that must be
  consistent (sessions, turns, reports). MongoDB holds documents whose shape evolves quickly
  (chat, coach context, logs). S3 holds bytes. NATS holds work.
- **Nginx only at the edge.** The SPA is static; there is no server-side rendering tier to operate.

---

## 6. Backend architecture

### 6.1 Module map

```mermaid
flowchart TB
    subgraph api["API layer · app/api/v1"]
        auth["auth"]
        onboarding["onboarding"]
        vault["vault"]
        tracks["tracks"]
        interviews["interviews"]
        feedback["feedback"]
        admin["admin"]
        dev["dev (local only)"]
    end

    subgraph services["Service layer · app/services"]
        onbS["onboarding_service"]
        convS["conversation_store"]
        vaultS["vault_service"]
        resumeS["resume_service"]
        readS["readiness"]
        prepS["preparation_review"]
        intelS["candidate_intelligence"]
        careerS["career_intelligence"]
        trackS["track_service"]
        intS["interview_service"]
        feedS["feedback_service"]
        weakS["weakness"]
        progS["progression_policy"]
        probeS["probe"]
        adminS["admin_service"]
    end

    subgraph agents["Agent layer · app/agents"]
        onbA["onboarding coach"]
        trackA["track creator"]
        planA["question plan"]
        intA["interviewer"]
        assistA["assistance"]
        feedA["feedback agent"]
        qualA["question quality + dedupe"]
        personaA["personas"]
    end

    subgraph gateway["Gateway · app/gateway"]
        llmG["llm"]
        structG["structured"]
    end

    subgraph data["Persistence · app/db + app/models"]
        sql[("SQLAlchemy / Postgres")]
        mdb[("Motor / Mongo")]
        obj[("boto3 / S3")]
        bus[("NATS events")]
    end

    api --> services
    services --> agents
    agents --> gateway
    services --> data
    gateway --> llmG
    structG --> llmG
```

### 6.2 Layers and rules

| Layer | Contents | Rules |
|-------|----------|-------|
| **API** | Routers, request/response schemas, dependency injection | No business logic beyond validation and translating errors to HTTP |
| **Service** | Business workflows, transactions, policy | Owns commits; may call agents and stores; must be usable by both API and worker |
| **Agent** | Prompt construction, structured LLM contracts, local policy guards | No domain queries; receives a payload (and an optional logging handle) and returns typed output |
| **Gateway** | HTTP to LiteLLM, retries, cooldowns, schema repair, logging | Never leaks provider errors verbatim to users |
| **Persistence** | SQLAlchemy models, Motor collections, S3 client, NATS events | One connection/session per request or job; no global mutable clients in request paths |

### 6.3 Request lifecycle

```mermaid
flowchart LR
    req["HTTP request"] --> rid["RequestIdMiddleware<br/>bind request_id"]
    rid --> sess["SessionMiddleware<br/>OAuth state cookie"]
    sess --> cors["CORS<br/>frontend origin only"]
    cors --> router["Router"]
    router --> dep["get_current_user<br/>decode ic_access JWT"]
    dep --> svc["Service call"]
    svc --> tx["SQLAlchemy transaction<br/>+ Mongo / S3 as needed"]
    tx --> resp["JSON response"]
    svc -.->|"LLM needed"| gw["Gateway → LiteLLM"]
    gw -.-> svc
```

Key properties:

- **Request IDs** are bound into structured logs, so one request can be traced across service and
  gateway log lines.
- **Authentication is cookie-based**, not `Authorization` headers. The SPA calls `fetch` with
  `credentials: "include"`; the backend validates the access token on every protected route.
- **Errors are mapped deliberately.** `LLMGatewayError` carries a cause (`rate_limited`,
  `overloaded`, `model_not_found`, `auth_failed`, `schema_rejected`, `timeout`, `network`,
  `unknown`) and a retry-after hint; routers translate these into actionable HTTP responses
  instead of generic 500s.

### 6.4 Synchronous versus asynchronous work

| Work | Path | Why |
|------|------|-----|
| Auth, profile, vault CRUD | Synchronous | Small, transactional, user waits |
| Resume upload + parsing | Synchronous request, bounded | User needs immediate confirmation; text extraction is local |
| Onboarding chat turn | Synchronous (one LLM call) | Conversational latency matters; idempotency and rate limits protect the endpoint |
| Track creation | Synchronous insert + async authoring | Brief authoring is 4–6 LLM calls; the UI polls `brief_status` |
| Interview start | Synchronous | Must validate brief readiness, guided lock, and open-session conflicts |
| Answer submission | Synchronous (one LLM call + policy) | The next question must appear immediately |
| Report generation | Asynchronous worker | Multiple LLM calls, must survive disconnects and retries |
| Readiness audit | Synchronous with cache + rate limit | User-initiated, cached by vault content hash |
| Admin analytics | Synchronous, on demand | MVP scale; no caching layer yet |

---

## 7. Frontend architecture

### 7.1 Structure

```mermaid
flowchart TB
    subgraph shell["App shell"]
        authCtx["AuthContext<br/>user + loading"]
        header["AppHeader"]
        sidebar["DashboardSidebar"]
        guard["Route guards<br/>auth + admin"]
        boundary["ErrorBoundary"]
    end

    subgraph routes["Routes"]
        signin["/ · SignInPage"]
        dash["/ · DashboardPage"]
        onboard["/onboarding"]
        profile["/profile"]
        readiness["/readiness"]
        track["/tracks/:trackId"]
        interview["/tracks/:trackId/interview/:sessionId"]
        report["/tracks/:trackId/report/:sessionId"]
        adminO["/admin"]
        adminU["/admin/users"]
        adminD["/admin/users/:userId"]
    end

    subgraph data["Data layer"]
        apiClient["api&lt;T&gt;()<br/>fetch + credentials"]
        query["TanStack Query<br/>cache + polling"]
        types["Shared TypeScript types"]
    end

    authCtx --> guard
    guard --> routes
    routes --> query
    query --> apiClient
    apiClient --> types
```

### 7.2 Route map

| Route | Page | Access | Notes |
|-------|------|--------|-------|
| `/` | Dashboard | Authenticated | Tracks, profile review, assessments, recommendations |
| `/onboarding` | Onboarding | Authenticated | Immersive layout; chat, resume, goals |
| `/profile` | Profile | Authenticated | Vault editing and resume management |
| `/readiness` | Readiness | Authenticated | Claim audit with questions, tips, phrasing |
| `/tracks/:trackId` | Track detail | Owner | Brief, question bank, actions |
| `/tracks/:trackId/interview/:sessionId` | Interview | Owner | Immersive; timer, turn, coding workspace |
| `/tracks/:trackId/report/:sessionId` | Report | Owner | Polls until ready; diagnostics |
| `/admin`, `/admin/users`, `/admin/users/:userId` | Admin | `is_admin` | Overview, user list, per-user detail |

### 7.3 Frontend design choices

- **Server state is owned by TanStack Query.** Pages do not mirror server data into global stores;
  mutations invalidate the relevant query keys. This keeps polling and cache invalidation explicit.
- **Polling is scoped.** Only in-flight work polls: tracks with `brief_status === "authoring"` and
  reports that are not ready. Polling stops when the work completes; the interview timer is a local
  clock tick, not a network poll.
- **Heavy routes are lazy-loaded.** Monaco and the report/admin/readiness pages are split out of the
  initial bundle (`React.lazy` + `Suspense`).
- **Auth is a single context.** `AuthContext` loads `/auth/me` once, exposes `user`, and renders
  `SignInPage` when unauthenticated. Admin routes are guarded client-side and enforced server-side.
- **The interview and onboarding use an immersive layout.** No dashboard sidebar; the full viewport
  is reserved for the conversation or editor, with a leave guard to prevent accidental loss.
- **Types mirror the API contract.** `frontend/src/lib/api.ts` contains the type surface for tracks,
  sessions, reports, readiness, and career intelligence, reducing drift between layers.

---

## 8. Data architecture

### 8.1 Store responsibilities

| Store | Data | Why this store |
|-------|------|----------------|
| **PostgreSQL** | Users, vault items, tracks, briefs, sessions, turns, reports, progression | Relational integrity, transactions, cascading deletes, unique constraints for idempotency |
| **MongoDB** | Onboarding conversations, coach context, profile review, LLM call logs, readiness cache | Nested, evolving documents; append-heavy chat; cheap TTL-style cleanup |
| **SeaweedFS** | Resume PDFs | Binary blobs belong in object storage, not a relational row |
| **NATS JetStream** | Feedback, authoring, graph-backfill, and analytics jobs | Durable at-least-once delivery with consumer acknowledgements |
| **Qdrant** | Vault and concept vectors | Near-duplicate concept names and retrieval. A Qdrant outage degrades retrieval; it does not fail `/readyz` |

Postgres also holds `concept_nodes`, `session_metrics`, `user_concept_mastery` (including `revision_step`), `user_answer_patterns`, `analytics_daily`, and `session_turns.integrity`. Mongo holds `interview_traces`, `deep_dive_runs`, `incidents`, and `deletion_requests`. Hire-signal documents stay on the session row and are admin-only.

### 8.2 Entity–relationship model

```mermaid
erDiagram
    USERS ||--o{ VAULT_ITEMS : owns
    USERS ||--o{ TRACKS : creates
    USERS ||--o{ INTERVIEW_SESSIONS : runs
    USERS ||--o{ FEEDBACK_REPORTS : receives
    TRACKS ||--o{ INTERVIEW_BRIEFS : "versioned briefs"
    TRACKS ||--o{ INTERVIEW_SESSIONS : hosts
    TRACKS ||--o| PROGRESSION_STATES : "tracks progress"
    INTERVIEW_SESSIONS ||--o{ SESSION_TURNS : contains
    INTERVIEW_SESSIONS ||--o| FEEDBACK_REPORTS : produces

    USERS {
        uuid id PK
        string google_sub UK
        string email UK
        string name
        string professional_title
        jsonb skills
        datetime onboarding_completed_at
        datetime created_at
    }

    VAULT_ITEMS {
        uuid id PK
        uuid user_id FK
        string category
        string title
        jsonb details
        string source
        datetime updated_at
    }

    TRACKS {
        uuid id PK
        uuid user_id FK
        string track_type
        string subject
        string company
        text jd_text
        string status
        string brief_status
        datetime archived_at
    }

    INTERVIEW_BRIEFS {
        uuid id PK
        uuid track_id FK
        int version
        jsonb content
        datetime created_at
    }

    INTERVIEW_SESSIONS {
        uuid id PK
        uuid track_id FK
        uuid user_id FK
        string mode
        int duration_minutes
        string status
        jsonb question_plan
        datetime created_at
        datetime completed_at
    }

    SESSION_TURNS {
        uuid id PK
        uuid session_id FK
        int turn_index
        string question_area
        text question
        text answer
        string question_type
        string evaluation_coverage
        jsonb evaluation_strengths
        jsonb evaluation_gaps
        jsonb evaluation_detail
        int assistance_level
        jsonb assistance_events
        bool assisted
        datetime asked_at
        datetime answered_at
    }

    FEEDBACK_REPORTS {
        uuid id PK
        uuid session_id FK
        uuid track_id FK
        uuid user_id FK
        jsonb content
        datetime created_at
    }

    PROGRESSION_STATES {
        uuid id PK
        uuid track_id FK
        int strict_completed
        string guided_state
        datetime updated_at
    }
```

**Constraints that carry business meaning**

- `feedback_reports.session_id` is **unique** — report generation is idempotent by construction.
- `progression_states.track_id` is **unique** — at most one progression row per track.
- `users.google_sub` and `users.email` are unique — one account per Google identity.
- Vault items, tracks, sessions, turns, and reports cascade through their owning user, track, or
  session. Deleting a user removes the dependent rows; archiving a track hides it without deleting
  its briefs, sessions, or reports.
- Session turns are ordered by `turn_index`, which is assigned per session.
- Explorative sessions add `interview_sessions.engine`, `concept_state`, `agenda`, and `hire_signal`. `concept_nodes` stores the track graph. `session_metrics` and `user_concept_mastery` are admin-only rollups written when an explorative session completes. `hire_signal` never appears on candidate JSON.

### 8.3 MongoDB collections

| Collection | Key | Shape | Purpose |
|------------|-----|-------|---------|
| `onboarding_conversations` | `user_id` (unique) | Messages, `coach_context`, `phase`, `profile_review`, archived conversations, active conversation id | Durable coach state and chat history |
| `llm_call_logs` | generated | Model, tokens, latency, outcome, request metadata | Cost/usage analytics and debugging |
| `readiness_cache` | `user_id` + `content_hash` | Serialized readiness result | Avoid re-running audits when the vault has not changed |

`db/mongo.py` also blocks use of the production database name under pytest, which prevents a test
run from mutating shared data.

### 8.4 Consistency and idempotency

| Risk | Mitigation |
|------|------------|
| Duplicate report generation | Unique `session_id` on `feedback_reports`; insert-if-absent semantics |
| Duplicate chat replies on retry | Client `message_id`; cached reply lookup before any LLM call |
| Duplicate job delivery | Worker checks persisted state before writing; report path is idempotent |
| Lost job after publish failure | Worker catch-up scan finds completed sessions without reports |
| Open sessions piling up | Start path reuses or aborts orphan sessions; cleanup aborts empty sessions after a cutoff |
| Concurrent catch-up runs | PostgreSQL advisory lock ensures a single catch-up scanner |

---

## 9. Workflow: onboarding, vault, and resume

### 9.1 Onboarding conversation

The coach is a stateful, multi-phase conversation. It is not a generic chatbot: it extracts
structured claims, asks for clarification, and moves the candidate toward a reviewable profile.

```mermaid
sequenceDiagram
    autonumber
    actor C as Candidate
    participant UI as Onboarding page
    participant API as onboarding router
    participant SVC as onboarding_service
    participant CS as conversation_store
    participant PG as PostgreSQL
    participant MG as MongoDB
    participant GW as LLM gateway

    C->>UI: Open onboarding
    UI->>API: GET /onboarding/state
    API->>CS: load conversation by user_id
    CS->>MG: find onboarding_conversations
    MG-->>CS: messages, coach_context, phase
    API->>PG: load vault summary and profile
    API-->>UI: phase, history, vault summary, starters

    C->>UI: Send a message
    UI->>API: POST /onboarding/chat {message, message_id}
    API->>CS: idempotent reply lookup
    API->>CS: check chat rate limit (20 rpm)
    API->>SVC: chat(...)
    SVC->>GW: structured onboarding turn
    GW-->>SVC: reply + extracted items + next phase
    SVC->>PG: insert/update vault items
    SVC->>MG: append messages, update coach_context
    SVC-->>API: reply payload
    API-->>UI: assistant reply + vault delta
```

**Phases.** The conversation moves through profile intake (who the candidate is), goal discovery
(what they are targeting), and review (confirm what was captured). The state endpoint exposes the
phase so the UI can render the right panel: chat, goal selector, or profile review.

**Idempotency and rate limiting.** A client-supplied `message_id` is checked against the stored
conversation before any model call. A Mongo-backed rate limiter caps onboarding chat at 20 requests
per minute per user by default. Both protections exist because chat endpoints are the most
expensive and most retried surface in the product.

**Structured extraction.** The coach returns both prose and structured vault mutations. The service
validates and applies them transactionally; the candidate can edit the result in the vault. This
keeps the conversation natural while the database stays clean.

### 9.2 Resume ingestion

```mermaid
flowchart TD
    upload["POST /vault/resume<br/>multipart PDF"] --> validate["validate MIME + size<br/>pypdf readable"]
    validate -->|"invalid"| reject["4xx with machine code"]
    validate -->|"valid"| store["store PDF in S3<br/>bucket resumes, user prefix"]
    store --> text["extract text per page"]
    text --> llm["structured extraction<br/>education, projects, experience, skills"]
    llm --> dedupe["near-duplicate detection"]
    dedupe --> merge["merge into vault items<br/>source=resume"]
    merge --> review["profile review<br/>confirmed / needs clarification / not assessed"]
    review --> ui["candidate edits or confirms"]
```

Key behaviours:

- **Bounded input.** The upload is validated as a PDF and parsed before any LLM call. A corrupt or
  encrypted file fails fast with a user-safe error code.
- **Source tracking.** Items carry `source` (`manual`, `resume`, `onboarding_chat`) so the UI can
  explain where a claim came from and so reset flows can target resume-derived data.
- **Duplicate handling.** Near-duplicate detection compares titles and details; the candidate
  resolves conflicts rather than the system silently overwriting their edits.
- **Reprocessing.** The latest resume object can be reprocessed without re-uploading, which supports
  parser or prompt improvements.
- **Reset preview.** Resume-derived data can be previewed and removed without touching manual items.

### 9.3 Readiness audit

The readiness audit answers a narrow, useful question: *which claims on this resume will an
interviewer challenge, and how should the candidate prepare to defend them?*

```mermaid
flowchart LR
    items["Vault items<br/>projects + experience"] --> hash["content hash"]
    hash --> cache{"cached result?"}
    cache -->|"yes"| out["return cached audit"]
    cache -->|"no"| drafts["deterministic claim drafts"]
    drafts --> llm["LLM refinement<br/>questions, tips, phrasing"]
    llm --> ground["grounding checks<br/>excerpt must exist in source"]
    ground --> clamp["status clamp + sanitization"]
    clamp --> persist["persist cache"]
    persist --> out
```

- **Deterministic first pass.** Claims are drafted locally; the model refines them. This keeps the
  audit useful even when the model is unavailable.
- **Grounding is enforced.** A quoted excerpt must appear in the source text; generated questions
  and phrasing are sanitized. The system never invents a metric or a technology.
- **Status vocabulary is fixed.** Claims are `clear`, `add_detail`, or `be_ready`; the model may
  suggest a status but cannot escape the allowed set.
- **Cost control.** Results are cached by vault content hash and rate-limited per user.

### 9.4 Resume deep-dive

After a resume is stored, the candidate can optionally explain what the resume does not say:
personal contribution, impact, challenges, decisions, and unlisted achievements. It never blocks
tracks or interviews. Dismissing the dashboard card hides it until the next resume upload.

```mermaid
sequenceDiagram
    autonumber
    actor C as Candidate
    participant UI as Dashboard
    participant API as deep-dive router
    participant PLAN as deep_dive plan
    participant VAULT as PostgreSQL vault
    participant MG as MongoDB

    C->>UI: Upload a resume
    API->>MG: supersede active run, show prompt
    UI->>API: GET /onboarding/deep-dive/status
    API-->>UI: prompt show
    C->>UI: Start
    UI->>API: POST /onboarding/deep-dive/start
    API->>PLAN: build plan from vault items
    API->>MG: new conversation, mode deep_dive
    API-->>UI: first question
    C->>UI: Answer
    UI->>API: POST /onboarding/chat
    API->>PLAN: code chooses the next facet
    API->>VAULT: append facet text
    C->>UI: Not now or Skip
    API->>MG: prompt hidden until the next resume
```

Code chooses the facet. The model only extracts. A skip moves to the next item. A stop ends the
run. Answers are appended to the vault and embedded for later retrieval.

---

## 10. Workflow: tracks and brief authoring

### 10.1 Track creation

A track is the unit of preparation. It has one of three types:

| Type | Input | Authoring source |
|------|-------|------------------|
| `topic` | Subject, e.g. Operating Systems | Candidate vault + subject |
| `role` | Target role, e.g. Backend Engineer | Candidate vault + role expectations |
| `company_jd` | Company + job description text | JD text is authoritative; vault supplies candidate angles |

Creation is intentionally fast. The API writes the track with `brief_status = "authoring"` and
publishes a job. The UI shows the track immediately and polls until the brief is ready.

```mermaid
sequenceDiagram
    autonumber
    actor C as Candidate
    participant UI as Dashboard
    participant API as tracks router
    participant DB as PostgreSQL
    participant NATS as NATS JetStream
    participant W as Authoring worker
    participant GW as LLM gateway

    C->>UI: Create track
    UI->>API: POST /tracks {type, subject, company, jd}
    API->>DB: insert track (brief_status=authoring)
    API->>NATS: publish track-authoring.jobs
    API-->>UI: 201 track

    NATS->>W: deliver job (durable consumer)
    W->>DB: load track + vault + candidate intelligence
    W->>GW: author brief (structured JSON)
    GW-->>W: brief v1
    W->>GW: build/verify question bank
    GW-->>W: bank entries
    W->>DB: insert interview_briefs v1
    W->>DB: update track brief_status=ready

    loop while authoring
        UI->>API: GET /tracks (poll)
        API-->>UI: brief_status=authoring
    end
    UI->>API: GET /tracks (poll)
    API-->>UI: brief_status=ready
    UI->>API: GET /tracks/{id}/brief
    API-->>UI: brief content + question bank
```

### 10.2 Brief lifecycle

```mermaid
stateDiagram-v2
    [*] --> authoring : POST /tracks
    authoring --> ready : worker stores brief v1
    authoring --> failed : unrecoverable authoring error
    failed --> authoring : POST /tracks/{id}/reauthor-brief
    ready --> authoring : reauthor requested
    ready --> ready : new brief version stored
```

**Failure handling.** If authoring fails, the track remains visible with `brief_status = "failed"`
and a reauthor action. Interview start is blocked until a brief exists, so the product never opens
a session with no questions. A periodic catch-up also re-queues tracks stuck in `authoring`.

**Archiving is separate.** Track visibility (`archived_at`) is independent of brief readiness
(`brief_status`). Archiving hides a track from the default list, aborts any in-progress session on
it, and keeps the brief, completed sessions, and reports.

### 10.3 What a brief contains

| Field | Meaning | Used by |
|-------|---------|---------|
| `summary` | One-paragraph framing of the interview | UI, interviewer payload |
| `preparation_plan` | Ordered study actions | Track detail page |
| `competencies` | Named competencies with `core` / `important` / `nice_to_have` | Report assessment, dashboard |
| `question_areas` | Topics with guidance | Question plan, fallback selection |
| `candidate_angle_notes` | How to cross-examine the candidate's claims | Interviewer prompt |
| `question_bank` | Pre-validated questions with type, difficulty, rubric fields | Session pool, fallbacks |
| `domain_profile` | Discipline category, code/math usage, allowed question types, risk level | Question quality guards |
| `clarification_message` | Why the brief is underspecified, if applicable | UI |

### 10.4 Authoring pipeline

```mermaid
flowchart LR
    objective["Track objective"] --> author["author node<br/>brief + bank"]
    vault["Vault summary"] --> author
    intel["Candidate intelligence"] --> author
    author --> validate["local validation<br/>schema, domain profile,<br/>dedupe, sanitize"]
    validate --> bank["build_bank node<br/>drop near-duplicates,<br/>normalize types"]
    bank --> persist["persist brief v1"]
    persist --> ready["track ready"]
```

The LangGraph graph is deliberately small: `START → author → build_bank → END`. The heavy lifting is
the authoring call; the second node is deterministic normalization. This is a deliberate choice —
the workflow has one decision point, so a larger graph would add ceremony without control.

**Question bank quality.** Bank entries are typed (`coding`, `conceptual`, `behavioral`, `mcq`,
`code_read`, `case_study`, `numeric`). The bank is verified for objective coverage, answerability,
and non-duplication. If verification is weak, the entry is dropped rather than served. A track can
be created with a partially verified bank; it is never blocked by bank quality alone.

---

## 11. Workflow: the interview session

### 11.1 Session start

Starting a session enforces four preconditions:

1. The track belongs to the user and has a ready brief.
2. The requested mode is valid.
3. `guided` is unlocked for the track (three completed strict sessions).
4. There is no conflicting open session; orphan sessions are reused or aborted.

```mermaid
flowchart TD
    start["POST /tracks/{id}/sessions"] --> own{"owner + brief ready?"}
    own -->|"no"| err1["404 / 409"]
    own -->|"yes"| mode{"valid mode?"}
    mode -->|"no"| err2["422"]
    mode -->|"guided"| lock{"guided unlocked?"}
    lock -->|"no"| err3["403 guided_locked"]
    lock -->|"yes"| open{"open session exists?"}
    mode -->|"strict"| open
    open -->|"same track, answered"| err4["409 open_session_in_progress"]
    open -->|"empty orphan"| reuse["reuse/abort orphan"]
    open -->|"none"| create["create session<br/>plan + first question"]
    reuse --> create
    create --> out["201 session + turn 1"]
```

### 11.2 Turn loop

```mermaid
sequenceDiagram
    autonumber
    actor C as Candidate
    participant UI as Interview page
    participant API as interviews router
    participant SVC as interview_service
    participant DB as PostgreSQL
    participant GW as LLM gateway

    C->>UI: Submit answer
    UI->>API: POST /sessions/{id}/turns
    API->>SVC: submit_answer(...)
    SVC->>DB: load session + prior turns
    SVC->>SVC: deadline + turn-cap checks
    SVC->>DB: persist answer on current turn
    SVC->>GW: interviewer turn<br/>(evaluate + next question)
    GW-->>SVC: TurnDecision
    SVC->>SVC: apply_local_policy<br/>dedupe, difficulty, probes,<br/>closing rules
    SVC->>DB: write evaluation + next turn
    SVC-->>API: evaluation + next question
    API-->>UI: turn payload
```

All interview sessions run on the adaptive turn engine (`app/interview/turn_engine`). On start, `start_explorative` generates the opening question per session (falling back to a concept seed on failure or timeout); on each answer, `decide_explorative` evaluates the answer, updates per-concept confidence, chooses a move (including `coach` in guided mode), prevents cross-session repeats, and persists that state in the same transaction.

**The turn contract.** One request returns:

- the evaluation of the answer just given (coverage, strengths, gaps, detail),
- the next question (or a closing message if the session is complete),
- session progress (question index, remaining turns, minutes remaining).

**Deadline is the primary governor.** The session has a wall-clock deadline derived from
`duration_minutes` (clamped to 15–240 minutes). Even if the candidate has turns left, reaching the
deadline completes the session. The turn cap (default 15) is the secondary governor. This mirrors
real interviews, where time runs out before every topic is covered.

### 11.3 Session state machine

```mermaid
stateDiagram-v2
    [*] --> in_progress : start (brief ready)
    in_progress --> in_progress : answer submitted
    in_progress --> in_progress : assistance requested
    in_progress --> completed : turn cap reached
    in_progress --> completed : deadline reached
    in_progress --> completed : candidate finishes
    in_progress --> aborted : candidate aborts
    in_progress --> aborted : empty session closed on next start
    completed --> [*] : feedback job published
    aborted --> [*] : no feedback job
```

Only `completed` sessions produce reports and count toward progression. Aborted sessions preserve
their rows for audit but are not scored.

### 11.4 Question planning and adaptivity

```mermaid
flowchart LR
    brief["Brief question areas"] --> plan["question_plan<br/>N slots with topic + objective + difficulty"]
    plan --> bias["bias by weak areas<br/>and project defense"]
    bias --> payload["interviewer payload<br/>per turn"]
    payload --> llm["LLM proposes question"]
    llm --> policy["local policy"]
    policy -->|"duplicate"| rewrite["rewrite or pick from bank"]
    policy -->|"too hard after struggle"| easier["step difficulty down"]
    policy -->|"strong answer"| harder["step difficulty up"]
    policy -->|"topic exhausted"| next["move to next planned block"]
    rewrite --> serve["serve question"]
    easier --> serve
    harder --> serve
    next --> serve
```

**Planning is soft guidance, not a script.** Each session gets a plan of distinct objectives.
The interviewer may deviate when an answer opens a better follow-up, but the policy keeps the
session anchored to the plan and prevents topic drift.

**Difficulty adapts on evidence.** The decision includes a difficulty target. The local policy
compares it with the answer outcome and recent performance; repeated struggle lowers the target,
strong answers raise it. The model proposes, the policy bounds.

**Probes.** When an answer is shallow but promising, the interviewer asks a follow-up on the same
area instead of moving on. Probe context is stored with the turn's question metadata
(`probe_context`, `origin`) so the next decision knows a probe is in flight and does not loop
indefinitely.

### 11.5 Assistance (guided mode only)

```mermaid
flowchart TD
    stuck["Candidate requests assistance"] --> mode{"session mode"}
    mode -->|"strict"| deny["403 — assistance unavailable"]
    mode -->|"guided"| type{"question kind"}
    type -->|"conceptual"| c1["1 nudge"]
    c1 --> c2["2 clue"]
    c2 --> c3["3 explanation"]
    type -->|"coding"| k1["1 hint"]
    k1 --> k2["2 approach"]
    k2 --> k3["3 pseudocode"]
    k3 --> k4["4 starter code"]
    k4 --> k5["5 complete solution"]
```

Assistance is progressive and recorded. Each request increments `assistance_level`, appends an
`assistance_events` entry, and marks the turn `assisted`. A candidate cannot jump straight to the
answer, and the report can distinguish unaided performance from assisted performance.

### 11.6 Coding questions

- The question type is classified from the brief and the question text.
- The frontend opens the Monaco workspace with language templates (Python, Java, C).
- **Code is never executed.** The evaluator reviews the submitted code statically: approach,
  correctness signals, complexity statements, and edge cases. This removes an entire class of
  sandboxing and security risk while preserving the interview behaviour that matters.
- Coding assistance has five levels rather than three because the distance from "hint" to
  "working solution" is larger.

### 11.7 Personas

| Persona | Emphasis | Effect on the interview |
|---------|----------|-------------------------|
| **Balanced** | Coverage, clarity, progression | Default; even topic distribution |
| **Strict Architect** | Structure, fault tolerance, trade-offs | Prefers design and reliability probes |
| **Hiring Manager** | Ownership, delivery, impact | Prefers behavioural and project-defense angles |
| **Academic Deep-Diver** | Theory, complexity, fundamentals | Prefers depth and mathematical reasoning |

A persona changes **tone, probe angle, and mild slot ordering** — never scoring, rubric, question
count, or dedupe rules. This is enforced by keeping personas as prompt/metadata inputs rather than
policy branches.

### 11.8 Concept graph, confidence and hire signal

The session state machine in §11.3 is unchanged: a session is still `in_progress`, then `completed` or `aborted`. What changes is how the next question is chosen.

1. Track authoring writes a concept graph (or a flat fallback) onto the brief and into `concept_nodes`.
2. Session start builds a soft agenda from bar depth, weak concepts, and revision due dates. The opening question is the seed for the opening concept. No model call.
3. Each answer updates confidence in code. Vague answers stay shallow. Three turns on one concept force a neighbour. A wrap is refused while required concepts are still uncovered and at least 20% of the time remains.
4. Completion computes a code-only hire signal for admins, writes `session_metrics`, and blends mastery (`0.6` session + `0.4` previous).
5. Guided completed sessions can show a concept-confidence summary. Strict sessions and candidates never receive the verdict.
6. The same turn can stream over SSE after the row is committed. A failed stream falls back to the JSON POST. Paste and timing signals stay on the turn for admins and never appear in candidate JSON.
7. Weak concepts are scheduled for spaced revision. Repeated answer habits are shown on the report once a pattern has at least three opportunities.

---

## 12. Workflow: feedback, reports, and progression

### 12.1 Completion and job dispatch

When a session completes, the API writes the final session state and publishes a feedback job. The
publish is **best-effort and never fails the interview**: if NATS is down, the worker's catch-up
scan will find the completed session without a report and generate one.

```mermaid
sequenceDiagram
    autonumber
    actor C as Candidate
    participant UI as Interview page
    participant API as interviews router
    participant DB as PostgreSQL
    participant NATS as JetStream
    participant W as Feedback worker
    participant GW as LLM gateway

    C->>UI: Finish interview
    UI->>API: POST /sessions/{id}/complete
    API->>DB: status=completed, completed_at
    API->>NATS: publish feedback.jobs
    API-->>UI: completed

    NATS->>W: deliver job
    W->>DB: load session, turns, brief
    alt report already exists
        W->>W: skip (idempotent)
    else no report
        W->>GW: extract evidence per Q/A pair
        GW-->>W: coverage + observation + excerpt
        W->>GW: assess competencies + author report
        GW-->>W: FeedbackReportContent
        W->>DB: insert feedback_reports (unique session_id)
        W->>DB: apply progression policy
    end

    loop until ready
        UI->>API: GET /sessions/{id}/report
        API-->>UI: 404 report not ready
    end
    UI->>API: GET /sessions/{id}/report
    API-->>UI: 200 report content
```

### 12.2 Report generation pipeline

```mermaid
flowchart LR
    session["Completed session<br/>+ answered turns"] --> collect["collect transcript<br/>submitted answers only"]
    collect --> evidence["evidence extraction<br/>coverage, observation,<br/>verbatim excerpt"]
    evidence --> assess["assessment writer<br/>competencies + summary"]
    assess --> guard["guards<br/>schema, confidence,<br/>no invented answers"]
    guard -->|"LLM failure"| fallback["fallback report<br/>from saved per-turn evaluations"]
    guard --> persist["persist report"]
    fallback --> persist
    persist --> progression["apply progression policy"]
    progression --> done["report ready"]
```

**Evidence before assessment.** The first call extracts what each answer actually demonstrated. The
second call writes the report from that evidence. Separating the steps reduces hallucinated
strengths and makes each judgement traceable to a quote.

**Not-assessed is a first-class outcome.** If a question was skipped or never reached, the report
says so. Coverage is `COMPLETE`, `PARTIAL`, or `MINIMAL`, and competencies carry
`ASSESSED`, `PARTIALLY_ASSESSED`, `NOT_ASSESSED`, or `INSUFFICIENT_EVIDENCE` with a confidence
level. The system is designed to say "we don't know" rather than infer.

**Fallback is honest.** If model enrichment fails, the report is assembled from the evaluations
already saved on each turn, and the failure is logged for operators. The candidate still gets a
report; it is simply less synthesized, and it still excludes questions that were never answered.

### 12.3 Report content

| Field | Meaning |
|-------|---------|
| `summary_overview` | Narrative summary of the session |
| `coverage_status` | `COMPLETE` / `PARTIAL` / `MINIMAL` |
| `question_assessments` | Per-question coverage, observation, excerpt, optional score, complexity |
| `competency_assessments` | Competency name, status, level, observation, confidence |
| `strengths` | What the candidate demonstrably did well |
| `improvement_areas` | Specific gaps to work on |
| `unassessed_topics` | Topics not covered — explicitly not failures |
| `recommendations` | Concrete next actions |

The API also derives an `overall_score` from the structured content and returns it alongside the
report, but the score is a summary of evidence, not a substitute for it.

### 12.4 Progression policy

```mermaid
stateDiagram-v2
    [*] --> LOCKED : track created
    LOCKED --> LOCKED : strict session completed<br/>count below 3
    LOCKED --> UNLOCKED : third strict session completed
    UNLOCKED --> UNLOCKED : any later session
```

The rule is deliberately simple and lives in code, not in the agent:

- Only **completed strict** sessions count.
- The unlock threshold is **three**.
- `UNLOCKED` is permanent for the track.
- Guided sessions never advance the counter.

The report content influences progression only through its existence and completion status; the
agent cannot grant or revoke guided mode. This prevents prompt injection or model error from
changing access policy.

### 12.5 Weakness aggregation and career intelligence

Reports are not the end of the loop. Two derived views drive the next action:

- **Per-track weaknesses.** Answered turns are aggregated into weak, improving, and mastered
  concepts. This biases the next session's question plan toward weak areas.
- **Career intelligence.** The system composes readiness, knowledge gaps, project intelligence,
  competency evidence, recommendations, and a roadmap from the candidate snapshot and feedback
  history. The dashboard uses it to recommend the next track.

```mermaid
flowchart LR
    reports["Feedback reports"] --> weak["Weakness aggregation"]
    turns["Answered turns"] --> weak
    vault["Vault claims"] --> intel["Candidate intelligence"]
    sessions["Session history"] --> intel
    weak --> intel
    intel --> career["Career intelligence<br/>readiness, gaps, roadmap"]
    career --> dash["Dashboard recommendations"]
    weak --> next["Next session plan bias"]
    dash --> next
```

---

## 13. LLM gateway and structured output

### 13.1 Gateway responsibilities

The gateway is the only path from application code to a model. It provides:

1. **One protocol.** All calls are OpenAI-compatible chat completions against LiteLLM.
2. **Call profiles.** `interview-chat` and `structured-json` only select the call profile (chat
   or JSON parameters). The provider, model and key come from the caller's resolved model order
   (`app.llm_access`); LiteLLM only has wildcard provider routes.
3. **Fallback in the gateway.** The gateway walks the caller's model order entry by entry, each
   with its own key, when a model is cooling down, rejected or failing.
4. **Cooldowns.** The application tracks per-model failures and skips a model that is cooling down,
   returning a retry-after hint instead of hammering a rate-limited provider.
5. **Error normalization.** Provider failures become `LLMGatewayError` with a cause and a safe
   message.
6. **Usage logging.** Token counts, latency, model, and outcome are written to Mongo
   `llm_call_logs` for admin analytics.

```mermaid
flowchart TD
    call["chat_completion / structured_completion"] --> alias{"structured or chat?"}
    alias -->|"chat"| m1["interview-chat"]
    alias -->|"structured"| m2["structured-json"]
    m1 --> litellm["LiteLLM proxy"]
    m2 --> litellm
    litellm --> groq{"Groq healthy?"}
    groq -->|"yes"| ok["response"]
    groq -->|"rate limited / error"| gem["Gemini fallback"]
    gem -->|"ok"| ok
    gem -->|"error"| fail["LLMGatewayError<br/>cause + retry_after"]
    ok --> log["log usage to Mongo"]
    fail --> cool["mark model cooldown"]
```

### 13.2 Structured output

`gateway/structured.py` turns a Pydantic schema into a reliable contract:

```mermaid
flowchart LR
    schema["Pydantic model"] --> req["JSON schema<br/>+ strict instruction"]
    req --> invoke["chat completion"]
    invoke --> parse{"parse JSON"}
    parse -->|"fenced block"| strip["strip code fence"]
    parse -->|"invalid"| repair["repair attempt<br/>drop json_object mode"]
    strip --> validate{"Pydantic valid?"}
    repair --> invoke
    validate -->|"yes"| out["typed object"]
    validate -->|"no"| fail["structured error"]
```

Details that matter in practice:

- **Fence stripping.** Models sometimes wrap JSON in Markdown fences; the parser removes them.
- **Gemini schema flattening.** Unsupported keywords (`$defs`, `additionalProperties`, `title`, and
  similar) are removed before a schema is sent to Gemini, which otherwise rejects it.
- **Repair attempts.** A schema-rejecting call can be retried without JSON mode, which recovers
  cases where the provider's structured-output mode is stricter than the schema.
- **Bounded attempts and timeouts.** Authoring calls use one attempt plus one repair; interactive
  calls use short timeouts so a stuck provider does not freeze the UI.

### 13.3 Provider reality

The README describes a three-tier chain (Groq → NVIDIA NIM → Gemini). The **shipped LiteLLM
configuration is two-tier**: Groq primary, Gemini fallback, with NVIDIA NIM intentionally unused
because no key is configured. This document treats the configuration as the source of truth. Adding
NIM back is a config change, not a code change — which is the point of the gateway abstraction.

### 13.4 Profiles, budget, and mock mode

Prompt profiles (`default`, `compact`, `local-small`, `typo`) live in YAML. A missing profile falls back to `default`. Aliases in `aliases.yaml` name the chat, JSON, and embedding models, including OpenRouter and a local OpenAI-compatible base URL. A caller-supplied `timeout_s` still wins over the alias timeout. Daily token and cost budgets are recorded from successful call logs. `LLM_MODE=mock` answers from fixtures and never calls a provider. Failed calls are not written to `llm_call_logs`, so a provider error rate computed only from that collection stays at zero until a successful call is logged.

---

## 14. Security, privacy, and trust boundaries

### 14.1 Authentication flow

```mermaid
sequenceDiagram
    autonumber
    actor C as Candidate
    participant UI as SPA
    participant API as FastAPI
    participant G as Google

    C->>UI: Click sign in
    UI->>API: GET /auth/google/url
    API-->>UI: authorization URL + state
    UI->>G: redirect
    C->>G: consent
    G->>API: GET /auth/google/callback?code&state
    API->>G: exchange code for tokens
    G-->>API: profile (sub, email, name, picture)
    API->>API: upsert user by google_sub
    API-->>UI: redirect + Set-Cookie<br/>ic_access (15 min)<br/>ic_refresh (30 days)
    UI->>API: GET /auth/me
    API-->>UI: user + is_admin
```

- **Tokens are HttpOnly cookies.** JavaScript cannot read them, which limits XSS impact.
- **Access and refresh are separate.** Access tokens are short-lived (15 minutes by default);
  refresh tokens are long-lived (30 days) and rotated on refresh.
- **OAuth state is stored in a signed session cookie** (`SessionMiddleware`, `same_site=lax`) so the
  callback can verify it.
- **Admins are an allowlist.** `ADMIN_EMAILS` is parsed into a set; `require_admin` returns 403 for
  anyone else. Admin routes are also hidden in the UI, but server-side enforcement is authoritative.

### 14.2 Authorization model

| Resource | Rule |
|----------|------|
| Profile / vault | Owner only; every query filters by `user_id` |
| Tracks / briefs | Owner only; cross-user access returns 404, not 403, to avoid existence leaks |
| Sessions / turns | Owner only; session lookup joins the user |
| Reports | Owner only; report lookup verifies session ownership |
| Progression | Owner only, via track ownership |
| Admin analytics | `is_admin` allowlist |
| Dev endpoints | `APP_ENV=local` only; 404 otherwise |

### 14.3 Prompt-injection and data-boundary defenses

The product sends candidate-controlled text (resume, answers, chat) to models. The defenses are
layered:

- **Delimited untrusted blocks.** Candidate content is wrapped in explicit
  `UNTRUSTED_CANDIDATE_DATA_START/END` markers so the model can distinguish data from instructions.
- **Server-side validation of model output.** Every structured response is validated against a
  Pydantic schema; free-form text is sanitized where it is rendered.
- **Grounding checks.** Readiness excerpts must appear in the source. Feedback observations must be
  supported by the transcript.
- **Policy outside the model.** Turn caps, deadlines, guided locks, dedupe, and scoring boundaries
  are code. A model cannot talk its way past them.
- **No secret material in prompts.** Provider keys live in LiteLLM; the application never includes
  them in a model call.

### 14.4 Data handling

| Data | Storage | Retention / control |
|------|---------|---------------------|
| Resume PDF | S3, per-user prefix | Candidate can reprocess or reset resume-derived data |
| Vault claims | PostgreSQL, owned by user | Editable and deletable; cascades on user delete |
| Chat transcripts | MongoDB, keyed by user | Conversation archive capped at 50; candidate can delete conversations |
| Interview transcripts | PostgreSQL | Cascade on user deletion; retained when a track is archived |
| Reports | PostgreSQL | Cascade on user deletion; retained when a track is archived |
| LLM usage logs | MongoDB | Operational analytics; no raw prompt bodies by default |

Logging uses structured events and binds `request_id`; it deliberately does **not** log raw resume
text, answers, or tokens. Error labels use exception class names rather than messages, which avoids
leaking connection strings or provider responses.

---

## 15. Deployment and operations

### 15.1 Topology

```mermaid
flowchart TB
    subgraph compose["Docker Compose project — one default network"]
        fe["frontend (nginx)<br/>:8080"]
        api["backend-api :8000"]
        worker["backend-worker"]
        llm["litellm :4000"]
        pg[("postgres :5432")]
        mg[("mongo :27017")]
        sw[("seaweedfs :8333 (S3) / :9333")]
        nt[("nats :4222 / :8222")]
    end

    fe -->|"/api"| api
    api --> pg
    api --> mg
    api --> sw
    api --> nt
    api --> llm
    worker --> pg
    worker --> mg
    worker --> nt
    worker --> llm
```

<<<<<<< HEAD
Kubernetes manifests under `infra/k8s/base` carry the same settings, including `QDRANT_URL` and `OTEL_ENABLED` (default `false`). When tracing is on, the API exports OTLP spans for HTTP, `phase:<name>`, gateway calls, and NATS publish/consume. A one-shot migrate job applies Alembic before the API deployment rolls.

=======
>>>>>>> ensemble-interviewcopilot-interviewcopilot-hardening#rcckde-docs-truth-builder
**One network, not three.** `infra/docker-compose.yml` declares no `networks:` key, so
Compose places every service on the single default network it creates for the project.
There is no edge/app/data segmentation in this repository: all containers can reach each
other by service name, and the only boundary is the host-published ports listed in §15.2.
Do not read the diagram above as an isolation claim — the prod overlay narrows *published*
ports, but it does not split the network either.

### 15.2 Services and ports

| Service | Image | Host port (dev profile) | Purpose |
|---------|-------|-----------|---------|
| `frontend` | built from `frontend/` | 8080 | Nginx + SPA |
| `backend-api` | built from `backend/` | 8000 | FastAPI |
| `backend-worker` | built from `backend/` | — | NATS consumers + catch-up |
| `litellm` | `ghcr.io/berriai/litellm:main-stable` | 4000 | Model proxy |
| `postgres` | `postgres:16` | 5433 | Relational state |
| `mongo` | `mongo:7` | 27018 | Documents |
| `seaweedfs` | pinned image | 9000 | S3 API |
| `nats` | `nats:2` | 4222 / 8222 | JetStream + monitor |

Ports are deliberately offset (5433, 27018) to avoid collisions with local installations. The
frontend proxies `/api/` to `backend-api:8000` using Docker DNS with a short re-resolution window,
so deploys that recreate the backend do not leave Nginx pointing at a stale IP. These host ports
exist **only in the dev profile**: `infra/docker-compose.prod.yml` resets every port except the
frontend's 8080, so databases, NATS, LiteLLM and the backend stay reachable only from inside the
Compose network.

### 15.3 Configuration

Configuration is environment-driven (`pydantic-settings`). Locally, `Settings` reads the `.env` at
the checkout root, located by `repo_root()` (walking up to the directory containing `.git`), not by
a hardcoded container path. Containers receive values through injected environment variables from
compose and do not depend on an on-disk `.env`.

| Setting | Default | Effect |
|---------|---------|--------|
| `APP_ENV` | `local` | JSON logs outside local; dev endpoints only in local |
| `JWT_SECRET` | dev placeholder | Access/refresh token signing |
| `SESSION_SECRET` | dev placeholder | OAuth-state/session signing; must differ from `JWT_SECRET` |
| `ACCESS_TOKEN_TTL_MINUTES` | 15 | Access cookie lifetime |
| `REFRESH_TOKEN_TTL_DAYS` | 30 | Refresh cookie lifetime |
| `OAUTH_ENABLED` | `true` | When on, staging/prod require the Google OAuth keys below |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | empty | Google OAuth credentials |
| `ADMIN_EMAILS` | empty | Admin allowlist |
| `INTERVIEW_MAX_TURNS` | 15 | Turn cap per session |
| `ONBOARDING_CHAT_RPM` | 20 | Chat rate limit per user |
| `LITELLM_URL` / `LITELLM_MASTER_KEY` | `http://localhost:4000` / dev placeholder | Gateway endpoint and key |
| _(no provider key settings)_ | | Provider keys are stored encrypted in the database and managed in the app (Profile / Admin → Providers); the gateway sends the resolved key per request |
| `DATABASE_URL` / `MONGO_URL` / `NATS_URL` / `S3_*` | compose defaults | Store connections |

In `staging` and `prod`, startup fails fast if `JWT_SECRET`, `SESSION_SECRET`, `LITELLM_MASTER_KEY`,
`DATABASE_URL`, `S3_ACCESS_KEY` or `S3_SECRET_KEY` is empty or a known dev placeholder; Google OAuth
keys are also required while `OAUTH_ENABLED=true`. The error lists only the affected key **names**,
never their values.

### 15.4 Health and readiness

- `GET /healthz` — liveness only; returns `{"status": "ok"}`. Safe for container health checks.
- `GET /readyz` — dependency readiness. Probes PostgreSQL, MongoDB, NATS, LiteLLM, and S3
  concurrently with a 3-second timeout each. Returns `200` only when all five are `ok`, otherwise
  `503` with a per-dependency label. Failure labels are class names, never messages.

This distinction matters: a process can be alive but unable to serve useful traffic because Mongo
or the model gateway is down. Readiness keeps a half-down stack out of the load balancer.

### 15.5 Observability

| Signal | Where | Use |
|--------|-------|-----|
| Structured logs | stdout, JSON outside local | Request/job tracing with `request_id` |
| LLM call logs | MongoDB `llm_call_logs` | Tokens, cost, latency, model, outcome |
| NATS monitoring | `:8222` | Stream depth, consumer health |
| Health/readiness | `/healthz`, `/readyz` | Orchestrator and operator checks |
| Admin analytics | `/api/v1/admin/*` | Users, tracks, sessions, completion, cost rollups |

There is no distributed tracing backend in the current scope. Request IDs plus structured logs give
correlation across the API and gateway; the worker logs job IDs and session IDs, which are the
join keys for async work.

### 15.6 Deployment profiles and repository scope

The repository ships exactly two Compose files and no orchestration manifests:

| Profile | Files | Shape |
|---|---|---|
| Development | `infra/docker-compose.yml` | Standalone, convenient defaults, hot reload, databases/queue/gateway published on the host. Not for deployment. |
| Production-like (single node) | `infra/docker-compose.yml` + `infra/docker-compose.prod.yml` | Overlay only — always pass both files, dev first. All secrets required, no bind mounts or hot reload, host ports reset so only the frontend is published, healthchecks/restarts/log limits, and a one-shot `migrate` job gates the app services. |

Kubernetes is **out of repository scope**: there are no Kustomize/Helm manifests or cluster
configuration here. The containers are configurable entirely through environment variables, so
external manifests or managed services can run them, but no such deployment is shipped or
verified in this repository. TLS/ingress, backups, high availability, autoscaling and multi-node
stateful services are likewise not implemented by these Compose files.

---

## 16. Scalability, failure modes, and recovery

### 16.1 What scales horizontally

| Component | Scaling behaviour | Notes |
|-----------|-------------------|-------|
| `backend-api` | Stateless; scale behind a load balancer | Cookies and JWT are self-contained; no sticky sessions |
| `backend-worker` | Competing consumers on durable subscriptions | Catch-up guarded by an advisory lock |
| `litellm` | Stateless proxy | Provider rate limits become the real ceiling |
| `frontend` | Static files; CDN-friendly | Nginx can be replaced by any static host |
| PostgreSQL / Mongo / NATS | Vertical first; managed services for production | Current compose is single-node |

### 16.2 Failure modes and recovery

| Failure | User-visible effect | Recovery |
|---------|---------------------|----------|
| LLM rate limit / outage | Turn fails with a retryable message; cooldown prevents immediate retry storms | Gateway falls back to Gemini; cooldown expires; catch-up handles async work |
| NATS unavailable at completion | Interview completes normally; report is delayed | Worker catch-up scans completed sessions without reports |
| Worker crash mid-job | Job is redelivered (JetStream) | Idempotent insert by unique `session_id` |
| Brief authoring fails | Track shows `failed`; start is blocked | Reauthor action republishes the job; catch-up requeues stuck tracks |
| Mongo unavailable | Onboarding chat and readiness degrade; `/readyz` returns 503 | Core interview flow (Postgres) still works; readiness probe removes instance from rotation |
| S3 unavailable | Resume upload fails | `/readyz` reports it; parsed vault data remains intact |
| Duplicate submit / retry | No duplicate turn or report | Turn state and unique report constraint; client message IDs for chat |
| Open session left behind | New start is blocked on the same track | Start path reuses answered orphans and closes empty ones on the next start |
| Deadline passes mid-answer | Session completes; answer may be recorded or rejected depending on timing | Deadline check is authoritative; report reflects what was submitted |
| Phase exhausts its retry budget | The turn uses a deterministic fallback and the UI can retry | `run_phase` records an incident (module, phase, cause). Admins read `/admin/incidents` |
| A deletion step fails | The account delete stops and queues the rest | The healer retries `deletion_requests` and marks them healed when every store succeeds |
| Stuck authoring or a missing report | The track or report looks unfinished | The healer requeues authoring, backfills graphs, and scans for missing reports |

### 16.3 Known bottlenecks

1. **LLM latency dominates interactive turns.** The interviewer call is the critical path. Timeouts
   and fallbacks bound it, but a slow provider is felt directly.
2. **Free-tier tokens per minute.** Authoring uses several calls; the pipeline spaces bank calls to
   stay within limits. This is why authoring is asynchronous.
3. **Report generation throughput.** One worker process handles both feedback and authoring. Under
   load, reports queue behind authoring; splitting the consumers or scaling worker replicas is the
   natural next step.
4. **Admin analytics are on-demand.** MVP-scale aggregations scan tables and Mongo logs per request;
   caching or pre-aggregation is required before growth.
5. **Single-node stateful services.** Compose is a development topology, not a production HA design.

---

## 17. Testing and quality strategy

```mermaid
flowchart TB
    e2e["Playwright end-to-end<br/>make counts for live totals"] --> integ["Backend integration<br/>API + mocked LLM"]
    integ --> unit["Backend unit<br/>policy, gateway, services"]
    unit --> static["Static checks<br/>ruff, oxlint, TypeScript"]
```

| Layer | Tooling | What it protects |
|-------|---------|------------------|
| Backend unit | pytest, pytest-asyncio, mongomock-motor | Question policy, dedupe, gateway parsing/fallback, progression, readiness grounding |
| Backend integration | pytest with mocked LLM and test DBs | Auth, tracks, sessions, feedback lifecycle |
| Frontend E2E | Playwright | Sign-in shell, onboarding, dashboard, interview flow, report, admin guards |
| Static | Ruff (backend), oxlint + TypeScript (frontend) | Style, dead code, type errors |
| Live evaluation | `RUN_LIVE_EVAL=1` marker | Optional real-gateway checks; skipped by default |

**Safety in tests.** The Mongo layer refuses to use the application database while
`PYTEST_CURRENT_TEST` is set; tests use a dedicated database. This prevents a test run from
mutating real conversations. Integration suites that need real infrastructure are intentionally
separated from the default fast suite.

**What the tests encode as invariants:**

- guided mode cannot be started before three strict completions,
- a duplicate question is never served,
- a session cannot exceed its turn cap or deadline,
- IDK and too-short answers do not trigger an LLM call,
- report generation is idempotent,
- `/readyz` fails closed when a dependency is down,
- candidate data cannot cross user boundaries.

---

## 18. Key design decisions and trade-offs

| Decision | Alternative considered | Why chosen | Cost |
|----------|------------------------|------------|------|
| **Modular monolith** | Microservices per domain | One deployable, one transaction boundary, fast iteration for a small team | Less independent scaling; module discipline must be maintained by convention |
| **Two worker entry points, one image** | Separate feedback and authoring services | Shared models/services; simple ops | Consumers compete for one process; split when load requires |
| **Postgres for domain state, Mongo for documents** | Single database | Relational integrity for sessions/reports; flexible nested chat/log documents | Two stores to operate; no cross-store transactions |
| **NATS JetStream** | Celery / Redis / database polling | Durable at-least-once delivery, lightweight, already needed for events | Another infrastructure dependency; consumer semantics must be understood |
| **Async report generation** | Generate in the completion request | Survives disconnects; bounded request latency; retries possible | UI must poll; report is eventually consistent |
| **LiteLLM proxy** | Direct provider SDKs with app-level fallback | One protocol, config-driven routing, centralized keys | Extra container; another hop |
| **Policy in code, judgement in models** | Fully agentic orchestration | Predictable access, deadlines, and scoring; auditable | More code to maintain; model flexibility is bounded |
| **Evidence-first reports** | Single "grade this interview" call | Traceable judgements; honest not-assessed states | Two model calls per report; more tokens |
| **Static code review** | Sandboxed execution | No execution risk; simpler infrastructure | Cannot run tests; feedback is about approach, not pass/fail |
| **Cookie JWT, no server sessions** | Server-side session store | Stateless API scaling; HttpOnly protection | Refresh rotation and revocation need care |
| **Soft question plans** | Hard-coded question sequence | Adapts to answers while staying on objective | Requires dedupe and policy guards to prevent drift |

---

## 19. Known limitations and future work

### 19.1 Limitations

- **Text-only interview.** No voice pacing, filler-word analysis, or video presence.
- **No code execution.** Complexity and correctness are judged statically. `RUNNER_ENABLED` is false and the runner refuses to execute candidate code.
- **No mobile app yet.** The client is the web SPA. Bearer auth exists for a future client.
- **Redis is deferred.** Cooldowns and cache use the process and Mongo. There is no Redis container.
- **Single identity provider.** Google is the only sign-in option.
- **No cross-device real-time sync.** A session is resumed by polling, not by websockets.
- **Report latency.** Reports are asynchronous and may take tens of seconds under provider pressure.
- **Provider dependence.** Quality and latency vary with Groq/Gemini availability.
- **Admin analytics are MVP-scale.** On-demand scans will not hold at large data volumes.
- **Documentation drift.** The README's three-tier provider claim predates the current two-tier
  config; this HLD follows the config.

### 19.2 Natural next steps

| Area | Opportunity |
|------|-------------|
| Voice | Add speech-to-text and pacing metrics without changing the session state machine |
| Revocation | Add a token deny-list or refresh-token reuse detection |
| Worker scale | Split feedback and authoring consumers; add per-stream concurrency limits |
| Analytics | Pre-aggregate admin metrics; add cost budgets per user |
| Tracing | OpenTelemetry is optional and off unless `OTEL_ENABLED=true` |
| Evaluation | Add a curated gold set for question quality and report faithfulness |
| Accessibility | Keyboard-first interview flow, screen-reader labels for the editor |
| Multi-language | Localize the UI and interviewer tone without changing the brief schema |

---

## 20. Appendix

### 20.1 API surface

All paths are under `/api/v1` except the two probes. `DELETE /tracks/{id}` archives the track.

| Area | Endpoints |
|------|-----------|
| Auth | `GET /auth/google/url`, `GET /auth/google/callback`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`, `PATCH /auth/me` |
| Onboarding | `POST /onboarding/chat`, `POST /onboarding/starter`, `GET /onboarding/state`, conversation CRUD, `POST /onboarding/goals`, `POST /onboarding/complete`, `GET/PATCH /onboarding/review`, `POST /onboarding/review/refresh`, `POST /onboarding/review/start-recommended` |
| Vault | `GET/POST /vault/items`, `PATCH/DELETE /vault/items/{id}`, `POST /vault/resume`, `POST /vault/resume/reprocess`, `GET /vault/duplicates`, `POST /vault/duplicates/resolve`, `POST /vault/readiness`, resume reset preview/apply |
| Tracks | `POST /tracks`, `GET /tracks`, `GET /tracks/{id}`, `DELETE /tracks/{id}`, `POST /tracks/{id}/restore`, `POST /tracks/{id}/reauthor-brief`, `GET /tracks/{id}/brief` |
| Interviews | `GET /me/open-sessions`, `GET /tracks/{id}/open-session`, `POST /tracks/{id}/sessions`, `POST /sessions/{id}/abort`, `GET /sessions/{id}`, `POST /sessions/{id}/turns`, `POST /sessions/{id}/assistance`, `POST /sessions/{id}/complete` |
| Feedback | `GET /sessions/{id}/report`, `GET /tracks/{id}/progression`, `GET /me/assessments`, `GET /me/career-intelligence`, `GET /tracks/{id}/weaknesses` |
| Admin | `GET /admin/overview`, `GET /admin/users`, `GET /admin/users/{id}` |
| Ops | `GET /healthz`, `GET /readyz`, `POST /dev/llm-check` (local only) |

### 20.2 Glossary

| Term | Meaning |
|------|---------|
| **Vault** | The candidate's structured claims: education, projects, experience, skills |
| **Track** | A preparation goal: topic, role, or company + JD |
| **Brief** | Authored interview blueprint: competencies, areas, bank, plan |
| **Session** | One timed interview attempt against a track |
| **Turn** | One question, its answer, and its evaluation |
| **Strict mode** | Unaided interview; counts toward guided unlock |
| **Guided mode** | Interview with progressive hints; unlocked after three strict sessions |
| **Probe** | A follow-up question on the same topic |
| **Assistance level** | How much help has been revealed for the current question |
| **Evidence** | A quoted observation from an answer used to justify an assessment |
| **Progression state** | Per-track record of strict completions and guided lock status |
| **Candidate intelligence** | Composed snapshot of profile, projects, history, and preferences |
| **Career intelligence** | Readiness, gaps, recommendations, and roadmap derived from evidence |

### 20.3 Related documents

- `docs/design/InterviewCopilot_Product_Overview_and_User_Journey.md` — product vision and journeys
- `docs/design/InterviewCopilot_High_Level_Design_v0.2.md` — prior HLD proposal (superseded by this document)
- `docs/audits/INTERVIEWCOPILOT_COMPLETE_PRODUCT_AUDIT.md` — implementation audit and gap list
- `docs/audits/FULL_AGENT_INTELLIGENCE_AUDIT.md` — agent behaviour audit
- `docs/audits/INTERVIEWCOPILOT_POST_AUDIT_IMPLEMENTATION_ROADMAP.md` — remediation roadmap
- `README.md` — setup, stack, and endpoint quick reference

---

*End of document.*
