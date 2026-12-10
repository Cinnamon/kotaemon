# Second Brain — Quick Start Guide

> **Environment**: susu (DGX Spark) + tikva (Authelia) + Paperless + Kotaemon + Chrome DevTools MCP
> **Prerequisites**: OpenCode with MCP servers connected (`chrome-devtools`, `paperless-ngx`)

---

## 1. Start a Session

```bash
cd /home/dev/susu-spark-llm && opencode
```

Verify MCP servers:
```
✓ chrome-devtools  connected
✓ paperless-ngx    connected
```

---

## 2. Core Daily Workflows

### 2.1 Research → Capture → Organize

| Step | Command (in OpenCode) | What Happens |
|------|----------------------|--------------|
| **Browse** | `"Go to https://arxiv.org/search/?query=transformers and list the first 5 paper titles with links"` | Chrome MCP navigates, extracts data |
| **Capture** | `"Save each paper PDF to Paperless with tag 'research' and correspondent 'arxiv'"` | Chrome downloads → Paperless uploads + OCR |
| **Organize** | `"Tag all documents from correspondent 'arxiv' created today with 'transformers'"` | Paperless bulk tag |
| **Synthesize** | `"Search Paperless, Kotaemon, and Obsidian for 'attention mechanism' and give me a summary"` | Multi-source semantic search |

### 2.2 Debug a Service

```bash
# In OpenCode:
> "Open https://traefik.susu.avocado4ai.com/dashboard/, screenshot the routers page, and check for any red/failed services"
> "Navigate to Kotaemon UI at http://kotaemon.susu.home.arpa, type 'how does Traefik route work?' in chat, capture response"
> "Check ComfyUI at http://comfyui-susu.home.arpa — is it loaded? Get console logs if not"
```

### 2.3 Document-Driven Development

```bash
# Find context before coding:
> "Search Paperless for all docs tagged 'infrastructure' about 'traefik middleware' from last 30 days"
> "Get the docker-compose.yml for traefik from Paperless (search by filename)"
> "Open the Traefik dashboard, click 'Middlewares', screenshot the authelia-forwardauth config"

# After changes:
> "Save current Traefik dynamic config to Paperless tagged 'config' with note 'Updated 2026-12-07: added kotaemon tailnet router'"
```

---

## 3. Key MCP Commands Reference

### Chrome DevTools MCP

| Task | Natural Language Prompt |
|------|------------------------|
| Screenshot page | `"Screenshot https://grafana-susu.avocado4ai.com/d/llm-models"` |
| Click & extract | `"Go to Paperless, click 'Tags', get all tag names and counts"` |
| Form fill | `"Navigate to Kotaemon login, fill username 'admin', password 'Avo-648075', click login"` |
| Console logs | `"Open the service dashboard, check console for errors"` |
| Network requests | `"What API calls does the Kotaemon chat make when I send a message?"` |
| Performance | `"Run Lighthouse audit on https://docs.avocado4ai.com for mobile"` |
| PDF capture | `"Save current page as PDF to Paperless tagged 'capture'"` |

### Paperless MCP

| Task | Natural Language Prompt |
|------|------------------------|
| Search | `"Find all docs mentioning 'Authelia' tagged 'auth' from last 90 days"` |
| Upload | `"Upload /home/dev/susu-services/traefik/traefik-dynamic.yml as 'traefik-config' tagged 'config'"` |
| Bulk tag | `"Tag documents 45, 46, 47 with 'incident-2026-12'"` |
| Workflow | `"Create workflow: auto-tag PDFs from consume folder containing 'receipt' as 'expense'"` |
| System status | `"How many documents, correspondents, tags in Paperless?"` |
| Get content | `"Get full text of document 123"` |

### Kotaemon (RAG) — via UI or API

| Task | How |
|------|-----|
| Semantic Q&A | Open `http://kotaemon.susu.home.arpa` → Chat tab → Ask |
| Add Paperless source | Settings → Resources → Spaces → Paperless Archive → Test Connection → Enable |
| Rebuild index | Settings → Resources → File Index → Build Index |
| Tune retrieval | Settings → Retrieval → Top-K: 10, Rerank Top-K: 5 |

---

## 4. Service Endpoints Quick Reference

| Service | Public (Cloudflare + Authelia) | Tailnet (No Auth) | Internal (ai-net) |
|---------|-------------------------------|-------------------|-------------------|
| **Paperless** | `https://docs.avocado4ai.com` | `https://paperless-susu.avocado4ai.com` | `http://paperless-ngx:8000` |
| **Kotaemon** | — | `https://kotaemon.susu.avocado4ai.com` | `http://kotaemon:7860` |
| **Traefik Dash** | — | `https://traefik.susu.avocado4ai.com` | `http://traefik:4040` |
| **LiteLLM API** | — | `https://llm-susu.avocado4ai.com/v1` | `http://llm:8000/v1` |
| **Models UI** | — | `https://models.susu.avocado4ai.com` | `http://host.docker.internal:8760` |
| **ComfyUI** | — | `https://comfyui.susu.avocado4ai.com` | `http://host.docker.internal:8188` |
| **Grafana** | — | `https://grafana.susu.avocado4ai.com` | `http://grafana:3000` |
| **n8n** | `https://automation.avocado4ai.com` | `https://n8n.susu.avocado4ai.com` | `http://n8n:5678` |
| **MinIO Console** | — | `https://minio.susu.avocado4ai.com` | `http://minio:9001` |
| **MinIO S3** | — | `https://s3.susu.avocado4ai.com` | `http://minio:9000` |

**Tailnet-only (`.home.arpa`, no Authelia):**
- `llm-susu.home.arpa` — LiteLLM API
- `models-susu.home.arpa` — Models dashboard (⚠️ unauthenticated control)
- `grafana-susu.home.arpa` — Grafana

---

## 5. Common Patterns (Copy-Paste Ready)

### Pattern: Research a Topic End-to-End

```bash
# 1. Browse & collect
> "Search Google for 'Kubernetes gateway API 2026' and open top 3 results in tabs"
> "For each tab, extract title, URL, and first 500 chars of content"
> "Save each as PDF to Paperless with tag 'research' and correspondent 'web'"

# 2. Synthesize
> "Search Paperless for tag 'research' from today, and Kotaemon for 'gateway API', give me a combined summary with citations"

# 3. Create knowledge note
> "Create Obsidian note 'Kubernetes Gateway API 2026' with summary, links to Paperless docs, and key takeaways"
```

### Pattern: Debug Service Issue

```bash
> "Open Traefik dashboard, check if 'kotaemon' router shows UP"
> "If not, check Traefik logs for 'kotaemon' errors"
> "Open Kotaemon UI, try a test query, capture response or error"
> "Check Kotaemon container logs: 'docker logs kotaemon | tail -50'"
> "Verify Paperless source in Kotaemon: Settings → Resources → Spaces → Paperless Archive → Test Connection"
```

### Pattern: Auto-Import Documents

```bash
# Drop files in consume folder (auto-OCR + index)
cp ~/Downloads/*.pdf /home/dev/susu-services/paperless-ngx/consume/

# Or via MCP:
> "Upload all PDFs from ~/Downloads/Invoices to Paperless with correspondent 'Vendor', document_type 'Invoice', tag 'expense'"
```

### Pattern: Backup Critical Data

```bash
# Paperless (run weekly)
cd /home/dev/susu-services/paperless-ngx
docker exec paperless-db pg_dump -U paperless paperless > backup/paperless-db-$(date +%F).sql
tar -czf backup/paperless-media-$(date +%F).tar.gz media/

# Kotaemon
tar -czf /backup/kotaemon-$(date +%F).tar.gz /home/dev/susu-services/kotaemon/ktem_app_data/

# Obsidian (from host where it runs)
rsync -avz ~/Obsidian/ susu:/backup/obsidian-$(date +%F)/
```

---

## 6. Troubleshooting Quick Fixes

| Problem | Quick Fix |
|---------|-----------|
| **MCP won't start** | `opencode --debug 2>&1 \| grep -i mcp` → check Chrome path, Paperless API key |
| **Chrome MCP hangs** | `pkill -f chrome-devtools-mcp` → restart OpenCode |
| **Paperless connection refused** | `docker ps \| grep paperless` → `cd /home/dev/susu-services/paperless-ngx && docker compose restart` |
| **Kotaemon no results** | UI: Settings → Resources → File Index → Build Index; check Paperless source configured |
| **Authelia 403 / login loop** | Check tikva: `ssh tikva "docker logs authelia"`; verify Traefik middleware order |
| **LiteLLM model not found** | `curl http://localhost:8000/v1/models` → check `litellm/config.yaml` fallbacks |

---

## 7. Weekly Maintenance (5 min)

```bash
# 1. Paperless consume folder
ls -la /home/dev/susu-services/paperless-ngx/consume/

# 2. Kotaemon rebuild index (if new docs)
# In Kotaemon UI: Settings → Resources → File Index → Build Index

# 3. Clear Chrome MCP cache
rm -rf ~/.npm/_npx

# 4. Update MCP packages
npx -y chrome-devtools-mcp@latest --version
npx -y paperless-ngx-mcp@latest --version

# 5. Backup Paperless
/home/dev/scripts/backup-paperless.sh  # (create this script from section 5)
```

---

## 8. Emergency: Full Susu Restart Order

```bash
# 1. Infrastructure (Traefik first!)
docker compose -f /home/dev/susu-services/traefik/docker-compose.yml up -d
docker compose -f /home/dev/susu-services/paperless-ngx/docker-compose.yml up -d
docker compose -f /home/dev/susu-services/kotaemon/docker-compose.yml up -d

# 2. Host processes (systemd user services)
systemctl --user start comfyui
systemctl --user start tma1
systemctl --user start opencode-proxy

# 3. Verify
curl https://traefik.susu.avocado4ai.com/api/http/routers | jq '.[] | select(.name=="paperless")'
```

---

## 9. File Locations Summary

| Purpose | Path |
|---------|------|
| **Main guide** | `/home/dev/projects/second-brain-guide/second-brain-complete-guide.md` |
| **This quick-start** | `/home/dev/projects/second-brain-guide/quick-start-guide.md` |
| **OpenCode global config** | `/home/dev/susu-spark-llm/opencode.jsonc` |
| **Project config (Kotaemon)** | `/home/dev/susu-services/kotaemon/opencode.json` |
| **Paperless consume** | `/home/dev/susu-services/paperless-ngx/consume/` |
| **Kotaemon data** | `/home/dev/susu-services/kotaemon/ktem_app_data/` |
| **Traefik dynamic config** | `/home/dev/susu-services/traefik/traefik-dynamic.yml` |
| **LiteLLM router config** | `~/susu-spark-llm/litellm/config.yaml` |
| **Chrome DevTools SSH** | `/home/dev/susu-services/chrome-devtools-mcp/run.sh` |

---

## 10. One-Liner Cheatsheet

```bash
# Start research session
cd /home/dev/susu-spark-llm && opencode

# Capture page to Paperless
> "Save current page as PDF to Paperless tagged 'capture'"

# Search everything
> "Search Paperless, Kotaemon, and Obsidian for 'traefik middleware'"

# Debug service
> "Open service dashboard, screenshot, check console and network"

# Weekly backup
/home/dev/scripts/backup-paperless.sh
```

---

*Keep this file open in a tab. The comprehensive guide is in Paperless (Document ID 3, tag `second-brain-guide`).*
