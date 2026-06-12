# Lab 12 - Complete Production Agent

Final project ket hop cac yeu cau bat buoc cua Day 12:

- Multi-stage Dockerfile, non-root user, healthcheck
- API key authentication
- Redis-backed conversation history
- Redis-backed sliding-window rate limiting: 10 requests/minute/user
- Redis-backed monthly cost guard: 10 USD/user
- Health and readiness endpoints
- Graceful shutdown and structured JSON logs
- Docker Compose stack: Nginx, agent, Redis

## Run With Docker Compose

```powershell
$env:AGENT_API_KEY="replace-with-a-secret"
docker compose up --build
```

API duoc expose qua Nginx tai `http://localhost:8080`.

```powershell
curl.exe http://localhost:8080/health
curl.exe -X POST http://localhost:8080/ask `
  -H "X-API-Key: replace-with-a-secret" `
  -H "Content-Type: application/json" `
  -d '{\"user_id\":\"student\",\"question\":\"What is Docker?\"}'
```

Scale agent:

```powershell
docker compose up --build --scale agent=3
```

## Verify

```powershell
python check_production_ready.py
python -m pytest tests -q
docker compose config
```

## Railway Deployment

Public URL:

```text
https://aihotrotimquanan-production.up.railway.app
```

The deployed service uses Railway Redis and requires `X-API-Key` for `/ask`.
On June 12, 2026, `/health` and `/ready` returned HTTP 200, missing API key
returned HTTP 401, and request 11 from one user within a minute returned HTTP
429.

## Environment Variables

See `.env.example`. Never commit a real `.env` file or secret.
