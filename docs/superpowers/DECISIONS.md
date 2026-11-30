# Adaptive Interviewer — Decisions

- [P0 T1] Existing `collect_readyz` tests patched `app.main.httpx.AsyncClient`, which the shared-client refactor removed. Retargeted them at `app.gateway.llm.get_http_client` and expected `checks["qdrant"] == "ok"` — the litellm probe no longer constructs its own client, and the spec adds a degradable qdrant check.
- [P0 T1] `start_recommended_track` passed `request_id` into `create_track_with_brief`, which does not accept it (`test_complete_generates_persisted_review` TypeError on main). Dropped the unused kwarg; the route still accepts the header.
- [P0 T1] `test_callback_upserts_user_and_sets_cookies` asserted a redirect to port 8080, but `Settings.frontend_url` defaults to `http://localhost:5173` and the local `.env` matches that. Pinned `frontend_url` to `http://localhost:8080` inside the test so the assertion stays and does not depend on `.env`.
- [P0 T4] Resume extraction and readiness LLM calls are tagged `agent=onboarding` — they are not one of the seven interviewer agents, and resume/readiness feed onboarding. `question_quality` has no `structured_completion` call to tag.
- [P0 T5] `schedule_cooldown_persist` no-ops while `PYTEST_CURRENT_TEST` is set — the gateway suite cools models constantly and asserts the in-process mirror. Cache tests call `set_cooldown` directly, which still writes Mongo.
- [P0 T6] Qdrant client 1.20 with server image v1.12.4 — construct `AsyncQdrantClient(..., check_compatibility=False)` instead of moving off the pinned image.
