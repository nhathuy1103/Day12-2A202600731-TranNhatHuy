# Deployment Information

## Public URL

https://aihotrotimquanan-production.up.railway.app

## Platform

Railway

## Test Commands

```powershell
curl.exe https://aihotrotimquanan-production.up.railway.app/health
```

For the secured final project deployment:

```powershell
curl.exe -X POST https://aihotrotimquanan-production.up.railway.app/ask `
  -H "X-API-Key: YOUR_KEY" `
  -H "Content-Type: application/json" `
  -d '{\"user_id\":\"test\",\"question\":\"Hello\"}'
```

## Required Environment Variables

- `AGENT_API_KEY`
- `REDIS_URL`
- `RATE_LIMIT_PER_MINUTE=10`
- `MONTHLY_BUDGET_USD=10.0`
- `LOG_LEVEL=INFO`

## Verification

The final secured Railway deployment status is `SUCCESS`. On June 12, 2026:

- `/health` returned HTTP 200.
- `/ready` returned HTTP 200 with Redis storage.
- `/ask` without an API key returned HTTP 401.
- `/ask` with a valid API key succeeded.
- The 11th request from one user within a minute returned HTTP 429.

The final project can also be verified locally with `python
check_production_ready.py`, `pytest`, and Docker Compose.

Local final-project verification:

- Authentication: HTTP 401 without a key, HTTP 200 with a valid key.
- Rate limiting: requests 1-10 returned HTTP 200; request 11 returned HTTP 429.
- Readiness: HTTP 200 with Redis storage.
- Scaling: Nginx distributed requests across 3 agent replicas.
- Stateless history: conversation remained available through Redis.
- Graceful shutdown: SIGTERM produced `graceful_shutdown` and exit code 0.
- Automated checks: `11/11 checks passed`, `4 passed`.

## Screenshots

- [Deployment dashboard](screenshots/dashboard.png)
- [Service running](screenshots/running.png)
- [Railway healthcheck](screenshots/day12.png)
- [Docker build](screenshots/docker-build.png)
