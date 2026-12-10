# Kotaemon Deployment on susu

This document describes the operational deployment of Kotaemon on the susu host (DGX Spark / GB10).

## Overview

- **Host**: susu (192.168.1.8 / 100.78.1.92)
- **Container**: `kotaemon` (image `kotaemon-kotaemon:latest`, built from `Dockerfile` target `full`)
- **Network**: `ai-net` (Docker network, gateway 172.20.0.1)
- **Port**: 7860 (internal, not published to host)
- **Healthcheck**: `curl -sf http://127.0.0.1:7860/`

## Access URLs

| Environment | URL | Auth |
|-------------|-----|------|
| Public (Internet) | https://kotaemon.susu.avocado4ai.com | Authelia SSO (forward-auth) |
| Tailnet (Tailscale) | http://kotaemon.susu.home.arpa | None (identity stripped by Traefik) |
| Local LAN (Pi-hole) | http://kotaemon.susu.home.local | None |

DNS records managed by `dns-standby/push-local-records.sh` on susu.

## Traefik Routing

Defined in `/home/dev/susu-services/traefik/traefik-dynamic.yml`:

- **Router `tn-kotaemon`** (line ~817): Tailnet entrypoint, middleware `tailnet-strip-identity` → strips `Remote-User/Groups/Name/Email` headers
- **Router `kotaemon-tls`** (line ~824): Public TLS entrypoint, middleware `authelia-forwardauth` → validates via Authelia, passes identity headers
- **Service `kotaemon`** (line ~1255): Load balancer → `http://kotaemon:7860`

The container has `traefik.enable=false` — all routing is in the file provider (single routing table convention on susu).

## Environment Configuration (`.env`)

Located at `/home/dev/susu-services/kotaemon/.env` (chmod 600, gitignored).

Key variables:
```bash
# LLM Router (LiteLLM on susu:8000)
LLM_ROUTER_URL=http://llm-router:8000/v1
LLM_ROUTER_KEY=<from infisical>

# Vector Store (Qdrant on susu:6333)
QDRANT_URI=http://qdrant:6333
QDRANT_API_KEY=  # empty for local Qdrant

# Embeddings (Ollama on susu:11434)
KH_OLLAMA_URL=http://ollama:11434

# Database (hardcoded to sqlite in flowsettings.py:85, .env value ignored)
KH_DATABASE=postgresql+asyncpg://kotaemon:...@postgres:5432/kotaemon
```

**Note**: `flowsettings.py:85` hardcodes `KH_DATABASE` to sqlite (`sqlite:///.../sql.db`), so the Postgres URL in `.env` is not used. Users live in `ktem_app_data/user_data/sql.db`.

## Persistent Data

Mounted at `./ktem_app_data:/app/ktem_app_data`:
- `user_data/sql.db` — SQLite database (users, conversations, indexes)
- `user_data/vectorstore/` — Chroma fallback (unused, Qdrant configured)
- Uploaded documents, indexes, caches

## Dependencies (External Containers on susu)

| Service | Host:Port | Used For |
|---------|-----------|----------|
| LiteLLM Router | llm-router:8000 | LLM chat completions (`qwen4-35b-a3b`) |
| Qdrant | qdrant:6333 | Vector store (primary) |
| Ollama | ollama:11434 | Embeddings (`bge-m3`) |
| PostgreSQL | postgres:5432 | Configured but unused (see above) |
| Redis | redis:6379 | Sessions, rate limiting |
| Authelia | authelia:9091 | SSO (forward-auth) |

All on `ai-net` network.

## Known Issues & Workarounds

### 1. Login `AttributeError` (Fixed Dec 2026)
**Problem**: `auth_email = auth_email.get` then `auth_email.get(...)` → `'function' object has no attribute 'get'`
**Root cause**: Container image older than git HEAD; buggy code in image.
**Fix**: Rebuild image (`docker compose build && docker compose up -d`) after correcting `libs/ktem/ktem/pages/login.py`:
```python
auth_email = getattr(request, "headers", None)
if auth_email:
    email = auth_email.get("remote-email", "")  # correct
```

### 2. `KH_DATABASE` Ignored
**Problem**: `.env` sets Postgres but `flowsettings.py:85` hardcodes sqlite.
**Workaround**: Accept sqlite for now; or edit `flowsettings.py` to respect env var.

### 3. `ollama serve` in launch.sh (Harmless Noise)
**Problem**: `launch.sh:20` runs `ollama serve &` but ollama binary not in `full` image.
**Result**: `/app/launch.sh: 20: ollama: not found` on every boot.
**Impact**: None (embeddings served by external ollama container).
**Fix**: Remove or guard the line in `launch.sh`.

### 4. GraphRAG / Nano-GraphRAG Not Installed
**Warnings on startup**: Dependencies missing for GraphRAG retriever pipelines (index 2).
**Fix**: Add to `Dockerfile` or `pyproject.toml` if needed.

### 5. Qdrant API Key Warning
**Warning**: `Api key is used with an insecure connection.` (Qdrant client)
**Cause**: `QDRANT_API_KEY` set to empty string but passed anyway.
**Fix**: Omit `api_key` when empty, or use TLS.

## Operations

### Rebuild & Restart
```bash
cd /home/dev/susu-services/kotaemon
docker compose build
docker compose up -d
# wait for healthcheck (start_period: 120s)
```

### Check Health
```bash
docker ps --filter name=kotaemon --format '{{.Status}}'
curl -sf http://kotaemon.susu.home.arpa/ >/dev/null && echo OK
```

### View Logs
```bash
docker logs kotaemon -f --tail 100
```

### Database Inspection
```bash
docker exec kotaemon /app/.venv/bin/python -c "
from sqlmodel import Session, select
from ktem.db.models import User, engine
with Session(engine) as s:
    for u in s.exec(select(User)).all():
        print(f'{u.username} | {u.id}')
"
```

### Qdrant Collections
```bash
curl -s http://qdrant:6333/collections | jq
# kotaemon collections named: index_1, index_2, ...
```

## Git Workflow

- **Remotes**: `origin` = avocado4ai/kotaemon (fork), `upstream` = Cinnamon/kotaemon
- **Branch**: `main` (tracks `origin/main`)
- **Local changes**: Commit to `main`, push to `origin`, open PR to `upstream` if upstreamable
- **Untracked**: `opencode.json` (gitignored), `second-brain-guide/` (local docs)

## Security

- `.env` is `chmod 600` and gitignored (`.gitignore:466`)
- No secrets in image or compose file
- Authelia forward-auth gates public access
- Tailnet access has identity stripped (no SSO headers reach app)
- Pi-hole DNS records for local resolution

## Troubleshooting

| Symptom | Check |
|---------|-------|
| 502 Bad Gateway | Container healthy? `docker ps`, `docker logs kotaemon` |
| Login shows `User-id: None` | Authelia headers reaching app? Check Traefik middleware chain |
| Qdrant connection error | `QDRANT_URI` in `.env`, Qdrant container up, `curl qdrant:6333/health` |
| LLM errors | LiteLLM router health: `curl llm-router:8000/health` |
| Embeddings fail | Ollama: `curl ollama:11434/api/tags`, model `bge-m3` present |

## Updating from Upstream

```bash
git fetch upstream
git merge upstream/main  # or rebase
# resolve conflicts, test, rebuild
docker compose build && docker compose up -d
```
