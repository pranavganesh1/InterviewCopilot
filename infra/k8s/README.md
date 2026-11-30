# Kubernetes base

Apply with `kubectl apply -k infra/k8s/base` after replacing image tags and the example Secret.

Postgres, MongoDB, NATS, and LiteLLM are not in this base. `interviewcopilot-config` holds their URLs (`DATABASE_URL`, `MONGO_URL`, `NATS_URL`, `LITELLM_URL`). Point those at a managed service or at a chart you install separately (CloudNativePG, the MongoDB community operator, NATS Helm, and a LiteLLM Deployment). Qdrant is included because the app treats it as derived data that can be rebuilt.

`secret.example.yaml` is a placeholder. Do not put real credentials in git. Create `interviewcopilot-secrets` from a local env file and keep names that end in `SECRET`, `KEY`, or `PASSWORD` out of plain `value:` fields.

Images `interviewcopilot/api:local` and `interviewcopilot/frontend:local` match the Dockerfiles under `backend/` and `frontend/`. Retag them for the registry you push to.

Workers set `WORKER_ROLE` to `feedback`, `authoring`, `healer`, or `analytics`. The API Deployment probes `/healthz` and `/readyz` and allows 30 seconds to drain on SIGTERM.
