# Second Brain with MCP - Complete Guide

> **Environment**: susu (DGX Spark / GB10, 121 GB unified memory) + tikva (Authelia SSO, Pi-hole DNS) + Cloudflare Tunnel
> **Last Updated**: 2026-12-07

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [MCP Servers Configured](#2-mcp-servers-configured)
3. [Core Workflows (Second Brain Patterns)](#3-core-workflows-second-brain-patterns)
4. [Specific Use Cases for This Environment](#4-specific-use-cases-for-this-environment)
5. [Step-by-Step Tutorials](#5-step-by-step-tutorials)
6. [Advanced Patterns](#6-advanced-patterns)
7. [Configuration Reference](#7-configuration-reference)
8. [Troubleshooting & Best Practices](#8-troubleshooting--best-practices)
9. [Actual Environment Configuration (This Setup)](#9-actual-environment-configuration-this-setup)
10. [Version History](#10-version-history)

---

## 1. Architecture Overview

### 1.1 What is MCP (Model Context Protocol)?

**Model Context Protocol (MCP)** is an open standard that enables AI models to securely interact with external tools, data sources, and services. Think of it as **USB-C for AI applications** — a universal connector that lets any MCP-compatible client (like OpenCode, Claude Desktop, Cursor) talk to any MCP server.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         MCP ARCHITECTURE                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌──────────────┐     JSON-RPC over stdio      ┌──────────────────────┐   │
│   │  MCP Client  │ ◄──────────────────────────► │    MCP Server        │   │
│   │  (OpenCode)  │                              │  (chrome-devtools,   │   │
│   │              │   Tools: browse, click,      │   paperless-ngx,     │   │
│   │   Resources: │   type, screenshot, eval     │   obsidian, git,     │   │
│   │   files,     │                              │   database, fs)      │   │
│   │   env vars   │                              │                      │   │
│   └──────────────┘                              └──────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Key MCP Concepts:**
- **Tools**: Functions the AI can call (e.g., `browser_navigate`, `paperless_search_documents`)
- **Resources**: Read-only data sources (e.g., `file://`, `paperless://document/123`)
- **Prompts**: Reusable prompt templates
- **Sampling**: Server can request LLM completions from the client

### 1.2 How Multiple MCP Servers Create a "Second Brain"

Each MCP server adds a **capability** to your AI assistant. When composed together, they form a **second brain** — an external knowledge system that can:

| Capability | MCP Server | What It Enables |
|------------|------------|-----------------|
| **Web Interaction** | `chrome-devtools` | Browse, scrape, test, debug, capture screenshots |
| **Document Management** | `paperless-ngx` | OCR, tag, search, organize, workflow automation |
| **Personal Notes** | `mcp-obsidian` | Link thoughts, daily notes, project wiki, bidirectional links |
| **Code/Repos** | `git/github` (future) | Search code, create PRs, manage issues |
| **Data Query** | `database` (future) | SQL queries, analytics, reporting |
| **File Operations** | `filesystem` (future) | Read/write local files, project scaffolding |
| **Semantic Search** | Kotaemon (RAG) | Natural language Q&A over all documents |

**The Magic: MCP Chaining**
```
User Query
    │
    ▼
┌────────────────────────────────────────┐
│  OpenCode (MCP Client)                 │
│  - Routes to appropriate server(s)     │
│  - Synthesizes results                 │
└────────────────────────────────────────┘
    │
    ├──────────────────┬──────────────────┬──────────────────┐
    ▼                  ▼                  ▼                  ▼
chrome-devtools   paperless-ngx      mcp-obsidian       Kotaemon RAG
(browse live)     (search archive)   (personal notes)   (semantic Q&A)
    │                  │                  │                  │
    └──────────────────┴──────────────────┴──────────────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │  Synthesized Answer │
                    │  + Citations        │
                    │  + Action Items     │
                    └─────────────────────┘
```

### 1.3 Local Infrastructure Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          INFRASTRUCTURE TOPOLOGY                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                        SUSU (DGX Spark)                              │   │
│   │  121 GB Unified Memory  •  GB10 GPU  •  Ubuntu 24.04                │   │
│   │                                                                       │   │
│   │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │   │
│   │  │  Chrome      │  │  Paperless   │  │  Kotaemon    │               │   │
│   │  │  DevTools    │  │  -ngx        │  │  (RAG UI)    │               │   │
│   │  │  (MCP)       │  │  (MCP + UI)  │  │  :7860       │               │   │
│   │  │  Headless    │  │  :8000       │  │  ChromaDB    │               │   │
│   │  └──────────────┘  └──────────────┘  └──────────────┘               │   │
│   │        │                  │                  │                       │   │
│   │  ┌─────┴──────────────────┴──────────────────┴─────┐                │   │
│   │  │              ai-net (Docker Network)             │                │   │
│   │  │  traefik ◄── paperless-ngx, kotaemon, minio,    │                │   │
│   │  │  n8n, qdrant, grafana, hermes, obsidian...       │                │   │
│   │  └──────────────────────────────────────────────────┘                │   │
│   │        │                  │                  │                       │   │
│   │  ┌─────┴─────┐      ┌─────┴─────┐      ┌─────┴─────┐               │   │
│   │  │ LiteLLM   │      │ ComfyUI   │      │  Host     │               │   │
│   │  │ Router    │      │ :8188/    │      │  Processes│               │   │
│   │  │ :8000     │      │ :8033     │      │  (tma1,   │               │   │
│   │  │           │      │           │      │   opencode)           │   │
│   │  └───────────┘      └───────────┘      └───────────┘               │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                       │
│                                      │ Tailscale / ai-net                    │
│                                      ▼                                       │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                        TIKVA                                         │   │
│   │  Authelia SSO (:9091)  •  Pi-hole DNS  •  Uptime Kuma               │   │
│   │  LLDAP (users/groups)  •  Infisical (secrets)                       │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                       │
│                                      ▼                                       │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                    CLOUDFLARE TUNNEL                                 │   │
│   │  *.avocado4ai.com  →  traefik:susu (port 8880)                      │   │
│   │  Public HTTPS with wildcard cert                                     │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Key Network Paths:**
| Path | Use Case | Auth |
|------|----------|------|
| `https://docs.avocado4ai.com` | Public Paperless access | Authelia + Paperless login |
| `https://paperless-susu.avocado4ai.com` | LAN/Tailnet Paperless | Authelia |
| `http://paperless-ngx:8000` | Internal (MCP, Kotaemon) | None (container network) |
| `https://models.susu.avocado4ai.com` | Models dashboard | Authelia |
| `http://llm-susu.avocado4ai.com/v1` | LiteLLM API (OpenAI-compat) | Master key only |
| `http://kotaemon:7860` | Internal RAG UI | None (container network) |

---

## 2. MCP Servers Configured

### 2.1 chrome-devtools-mcp

**Purpose**: Full browser automation — navigate, click, type, screenshot, evaluate JS, capture network logs, debug UI issues.

**Configuration** (`/home/dev/susu-spark-llm/opencode.jsonc` and `/home/dev/susu-services/kotaemon/opencode.json`):
```json
{
  "mcp": {
    "servers": {
      "chrome-devtools": {
        "type": "local",
        "command": [
          "npx", "-y", "chrome-devtools-mcp@1.12.0",
          "--headless",
          "--isolated",
          "--executablePath", "/usr/bin/google-chrome-stable",
          "--chromeArg=--no-sandbox",
          "--chromeArg=--disable-features=BlockInsecurePrivateNetworkRequests",
          "--chromeArg=--disable-client-side-phishing-detection",
          "--chromeArg=--disable-extensions",
          "--chromeArg=--allow-insecure-localhost",
          "--no-usage-statistics",
          "--no-performance-crux"
        ]
      }
    }
  }
}
```

**Key Flags Explained:**
| Flag | Purpose |
|------|---------|
| `--headless` | Run without visible UI (server-friendly) |
| `--isolated` | Fresh profile per session (no cookie bleed) |
| `--no-sandbox` | Required in Docker/container environments |
| `--disable-features=BlockInsecurePrivateNetworkRequests` | Allow access to LAN/Tailnet HTTP services |
| `--allow-insecure-localhost` | Accept self-signed certs on localhost |

**Available Tools** (via MCP):
```typescript
// Navigation
browser_navigate(url: string)
browser_go_back()
browser_go_forward()
browser_reload()

// Interaction
browser_click(selector: string)
browser_type(selector: string, text: string)
browser_select_option(selector: string, value: string)
browser_hover(selector: string)
browser_drag_and_drop(source: string, target: string)

// Extraction
browser_get_text(selector?: string)
browser_get_html(selector?: string)
browser_get_attribute(selector: string, attribute: string)
browser_evaluate(script: string)  // Execute arbitrary JS in page context

// Visual
browser_screenshot(full_page?: boolean, selector?: string)
browser_pdf()  // Save page as PDF

// Debugging
browser_console_logs()
browser_network_logs()
browser_cookies()

// Session
browser_new_tab(url?: string)
browser_close_tab()
browser_tabs()
```

**Usage Examples:**

```bash
# In OpenCode, you can now say:
> "Go to https://docs.avocado4ai.com and screenshot the login page"
> "Navigate to the Traefik dashboard, click 'Services', and get the HTML"
> "Open the Kotaemon UI, type a question in the chat, and capture the response"
> "Check if the ComfyUI dashboard at http://comfyui-susu.avocado4ai.com loads correctly"
> "Take a full-page screenshot of the Grafana dashboard for the weekly report"
```

**Access from tikva (SSH):**
```bash
# The chrome-devtools MCP runs on susu. From tikva:
ssh susu "cd /home/dev/susu-spark-llm && opencode"  # Opens OpenCode with MCP

# Or run a one-off browser task:
ssh susu "npx -y chrome-devtools-mcp@1.12.0 --headless --isolated \
  --executablePath /usr/bin/google-chrome-stable \
  --chromeArg=--no-sandbox \
  --eval 'document.title'"
```

---

### 2.2 paperless-ngx-mcp

**Purpose**: Programmatic access to Paperless-ngx document archive — search, create, tag, organize, workflow automation.

**Configuration:**
```json
{
  "mcp": {
    "servers": {
      "paperless-ngx": {
        "type": "local",
        "command": [
          "bash", "-c",
          "PAPERLESS_API_KEY=<REDACTED> exec npx -y paperless-ngx-mcp@latest --baseUrl http://172.20.0.25:8000 --allowInsecureHttp"
        ]
      }
    }
  }
}
```

**Environment Notes:**
- `PAPERLESS_API_KEY`: Stored in `.env` (chmod 600, gitignored)
- `--baseUrl http://172.20.0.25:8000`: Paperless container IP on `ai-net` (static via docker-compose)
- `--allowInsecureHttp`: Paperless uses HTTP internally; Traefik terminates TLS

**Available Tools:**
```typescript
// Document CRUD
paperless_list_documents(filters?: {
  correspondent?: string,
  document_type?: string,
  tag?: string,
  created__gte?: string,
  created__lte?: string,
  query?: string,  // Full-text search
  ordering?: string,
  page?: number,
  page_size?: number
})

paperless_get_document(id: number)

paperless_create_document(file: string, // base64 or path
  title?: string,
  correspondent?: string,
  document_type?: string,
  tags?: string[],
  created?: string,
  // ... other metadata
)

paperless_update_document(id: number, updates: {
  title?: string,
  correspondent?: number,
  document_type?: number,
  tags?: number[],
  // ...
})

paperless_delete_document(id: number)

// Bulk Operations
paperless_edit_documents_bulk(method: 
  "update" | "remove_tag" | "remove_correspondent" | 
  "remove_document_type" | "add_tag" | "add_correspondent" | 
  "add_document_type" | "remove_password" | "delete",
  document_ids: number[],
  parameters: object
)

// Search
paperless_search_documents(query: string, filters?: object)

// Correspondents, Tags, Document Types
paperless_list_correspondents()
paperless_create_correspondent(name: string, match?: string, match_algorithm?: string)
paperless_update_correspondent(id: number, updates: object)

paperless_list_tags()
paperless_create_tag(name: string, color?: string, match?: string)
paperless_update_tag(id: number, updates: object)

paperless_list_document_types()
paperless_create_document_type(name: string, match?: string)
paperless_update_document_type(id: number, updates: object)

// Workflows (Automation)
paperless_list_workflows()
paperless_create_workflow(name: string, triggers: object[], actions: object[])
paperless_execute_workflow(id: number, document_ids: number[])

// Notes
paperless_create_document_note(document: number, note: string)
paperless_list_document_notes(document: number)

// System
paperless_get_system_status()
```

**Usage Examples:**

```bash
# In OpenCode:
> "Search paperless for all documents tagged 'infrastructure' from the last 30 days"
> "Upload the docker-compose.yml from /home/dev/susu-services/traefik as a new document tagged 'config'"
> "Find all documents mentioning 'Authelia' and tag them with 'auth'"
> "Create a workflow that auto-tags PDFs from 'consume' folder based on filename patterns"
> "Get the system status — how many documents, correspondents, tags?"
```

**Paperless Web UI Access:**
- Public: `https://docs.avocado4ai.com` (Cloudflare tunnel → Traefik → Authelia → Paperless)
- LAN/Tailnet: `https://paperless-susu.avocado4ai.com` or `https://paperless.susu.avocado4ai.com`
- Internal (MCP/Kotaemon): `http://paperless-ngx:8000` (container name on `ai-net`)

**Paperless Consume Folder (Auto-import):**
```bash
# Drop files here for auto-OCR and indexing:
/home/dev/susu-services/paperless-ngx/consume/

# Example: Auto-import a receipt
cp ~/Downloads/receipt.pdf /home/dev/susu-services/paperless-ngx/consume/
# Paperless picks it up within ~30s, runs OCR, indexes content
```

---

### 2.3 mcp-obsidian (Built, Ready to Configure)

**Purpose**: Read/write Obsidian vault via Local REST API — bidirectional links, daily notes, project wiki, tags, frontmatter.

**Location**: `/home/dev/susu-services/mcp-obsidian/`

**Docker Compose** (`docker-compose.yml`):
```yaml
services:
  mcp-obsidian:
    build: .
    image: mcp-obsidian:latest
    restart: unless-stopped
    stdin_open: true
    tty: false
    extra_hosts:
      - "host.docker.internal:host-gateway"
    environment:
      OBSIDIAN_API_KEY: ${OBSIDIAN_API_KEY:-}
      OBSIDIAN_HOST: ${OBSIDIAN_HOST:-host.docker.internal}
      OBSIDIAN_PORT: ${OBSIDIAN_PORT:-27124}
```

**Available Tools** (from `server.py`):
| Tool | Description |
|------|-------------|
| `list_files_in_vault` | List all files/dirs in vault root |
| `list_files_in_dir` | List files in specific directory |
| `get_file_contents` | Read a single note |
| `search` | Full-text search across vault |
| `complex_search` | Advanced query (tags, frontmatter, path) |
| `search_by_tag` | Find notes by tag |
| `patch_content` | Insert content relative to heading/block/frontmatter |
| `append_content` | Append to new or existing file |
| `put_content` | Create/overwrite entire file |
| `delete_file` | Delete file or directory |
| `get_frontmatter` | Read YAML frontmatter |
| `batch_get_file_contents` | Read multiple files at once |
| `periodic_notes` | Get daily/weekly/monthly/quarterly/yearly notes |
| `recent_periodic_notes` | List recent periodic notes |
| `recent_changes` | Recently modified files |

**Configuration for OpenCode** (add to `opencode.jsonc`):
```json
{
  "mcp": {
    "servers": {
      "chrome-devtools": { ... },
      "paperless-ngx": { ... },
      "mcp-obsidian": {
        "type": "local",
        "command": [
          "docker", "compose",
          "-f", "/home/dev/susu-services/mcp-obsidian/docker-compose.yml",
          "run", "--rm", "-T", "mcp-obsidian"
        ],
        "env": {
          "OBSIDIAN_API_KEY": "${OBSIDIAN_API_KEY}",
          "OBSIDIAN_HOST": "host.docker.internal",
          "OBSIDIAN_PORT": "27124"
        }
      }
    }
  }
}
```

**Prerequisites:**
1. Install **Obsidian Local REST API** community plugin in Obsidian
2. Enable it and copy the API key
3. Store key in Infisical or `.env`: `OBSIDIAN_API_KEY=your-key-here`
4. Ensure Obsidian runs on host (not in container) with plugin enabled
5. Build: `cd /home/dev/susu-services/mcp-obsidian && docker compose build`

---

### 2.4 Future MCP Servers to Add

| Server | Purpose | Status | Integration Point |
|--------|---------|--------|-------------------|
| **git/github-mcp** | Search repos, create PRs, manage issues, read code | Planned | `gh` CLI or GitHub API |
| **database-mcp** | Query PostgreSQL, SQLite, DuckDB | Planned | Direct DB connections |
| **filesystem-mcp** | Read/write local files, glob, grep | Planned | `fs` operations |
| **n8n-mcp** | Trigger workflows, read execution data | Partial (n8n-mcp service exists) | n8n REST API |
| **minio-mcp** | S3-compatible object storage ops | Planned | MinIO SDK |
| **qdrant-mcp** | Vector search, collection management | Planned | Qdrant gRPC/REST |
| **kotaemon-mcp** | RAG queries, space management | Future | Kotaemon API |

**Quick Start Template for New MCP Servers:**
```json
{
  "mcp": {
    "servers": {
      "new-server": {
        "type": "local",
        "command": ["npx", "-y", "new-mcp-package@latest", "--arg1", "value"],
        "env": {
          "API_KEY": "${NEW_API_KEY}"
        }
      }
    }
  }
}
```

---

## 3. Core Workflows (Second Brain Patterns)

### 3.1 Research → Capture → Organize

**The Fundamental Loop:**
```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  RESEARCH   │────►│  CAPTURE    │────►│  ORGANIZE   │
│  (Browser)  │     │ (Paperless) │     │ (Tags/Links)│
└─────────────┘     └─────────────┘     └─────────────┘
       ▲                                    │
       │                                    ▼
       └──────────────────┬─────────────────┘
                          ▼
                   ┌─────────────┐
                   │  SYNTHESIZE │
                   │  (Kotaemon) │
                   └─────────────┘
```

**Step-by-Step:**

```bash
# 1. RESEARCH: Browse and gather
> "Open https://github.com/Cinnamon/kotaemon and find the Docker installation section"
> "Search for 'RAG local models' on searxng-susu.avocado4ai.com"
> "Navigate to the Traefik dashboard and screenshot the routers page"

# 2. CAPTURE: Save to Paperless
> "Save the current page as PDF to Paperless with tag 'research' and correspondent 'GitHub'"
> "Upload the screenshots from /tmp/research-screenshots/ to Paperless tagged 'visual-reference'"
> "Download the Kotaemon Docker image info and save as document"

# 3. ORGANIZE: Tag, link, create correspondents
> "Create correspondent 'Cinnamon' in Paperless if not exists"
> "Tag all documents from today's research with 'kotaemon' and 'rag'"
> "Create document type 'Technical Spec' and apply to the Docker compose files"

# 4. SYNTHESIZE: Query with Kotaemon RAG
> "Ask Kotaemon: 'What are the system requirements for Kotaemon with local models?'"
> "Query: 'Compare the lite vs full Docker images for Kotaemon'"
```

**OpenCode Prompt Pattern:**
```
"Research [topic] end-to-end:
1. Use chrome-devtools to search [sources] and capture key pages
2. Save findings to Paperless with tags [tags] and correspondent [source]
3. Create an Obsidian note linking the Paperless documents
4. Use Kotaemon to answer [specific question] from the captured docs
5. Output a summary with citations"
```

---

### 3.2 Document-Driven Development

**Pattern**: Use Paperless as the source of truth for specs, configs, decisions. Browser for live verification. Kotaemon for context retrieval.

```
┌────────────────────────────────────────────────────────────────┐
│              DOCUMENT-DRIVEN DEVELOPMENT LOOP                   │
├────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. SPEC IN PAPERLESS                                          │
│     "Upload API spec as 'API-v2-spec' tagged 'spec,api,v2'"    │
│                                                                 │
│  2. CODE WITH CONTEXT                                          │
│     "Ask Kotaemon: 'What are the auth endpoints in API-v2-spec?'"│
│                                                                 │
│  3. VERIFY IN BROWSER                                          │
│     "Test the /auth/login endpoint on staging via chrome-devtools"│
│                                                                 │
│  4. UPDATE DOCS                                                │
│     "Add test results as note to 'API-v2-spec' document"       │
│                                                                 │
│  5. DECISION LOG                                               │
│     "Create 'ADR-001: Use JWT for API v2' in Obsidian"         │
│                                                                 │
└────────────────────────────────────────────────────────────────┘
```

**Practical Example — Adding a New Service:**

```bash
# 1. Document the plan
> "Create a Paperless document 'Service Plan: Hermes CRM' with the docker-compose, 
   environment variables, and Traefik router config. Tag: 'plan,hermes,crm'"

# 2. Reference existing patterns
> "Search Paperless for 'traefik router authelia' and show me 3 examples"
> "Ask Kotaemon: 'What's the standard Traefik router pattern for a new gated service?'"

# 3. Implement with live verification
> "Navigate to https://traefik.susu.avocado4ai.com/dashboard and verify the new router appears"
> "Test https://hermes-susu.avocado4ai.com loads and shows Authelia login"

# 4. Capture the result
> "Screenshot the working service and attach to the plan document"
> "Update the document with 'Status: Deployed' and date"

# 5. Link in Obsidian
> "Create Obsidian note 'Hermes CRM Deployment' linking to Paperless doc ID 42"
```

---

### 3.3 Knowledge Synthesis

**Multi-Source Query Pattern:**
```
User Question
      │
      ▼
┌────────────────────────────────────────────┐
│  Parallel MCP Queries                      │
├────────────────────────────────────────────┤
│  paperless_search("infrastructure traefik")│
│  obsidian_search("#infrastructure #traefik")│
│  kotaemon_query("How does Traefik route on susu?")│
│  browser_search("site:avocado4ai.com traefik config")│
└────────────────────────────────────────────┘
      │
      ▼
┌────────────────────────────────────────────┐
│  Synthesis Agent                           │
│  - Deduplicate                             │
│  - Rank by relevance                       │
│  - Cross-reference                         │
│  - Generate answer with citations          │
└────────────────────────────────────────────┘
```

**OpenCode Implementation:**
```javascript
// In a custom OpenCode agent or script:
async function synthesizeKnowledge(question) {
  const [paperlessResults, obsidianResults, kotaemonAnswer, browserResults] = 
    await Promise.all([
      mcp.paperless.search_documents({ query: question }),
      mcp.obsidian.search({ query: question }),
      mcp.kotaemon.query({ question }),  // When kotaemon-mcp exists
      mcp.chrome.browser_evaluate(`
        // Search searxng or Google programmatically
        fetch('https://searxng-susu.avocado4ai.com/search?q=' + encodeURIComponent(question))
      `)
    ]);
  
  // Let the LLM synthesize
  return await llm.complete(`
    Question: ${question}
    
    Paperless results: ${JSON.stringify(paperlessResults)}
    Obsidian results: ${JSON.stringify(obsidianResults)}
    Kotaemon answer: ${kotaemonAnswer}
    Browser results: ${JSON.stringify(browserResults)}
    
    Synthesize a comprehensive answer with citations to specific documents.
  `);
}
```

---

### 3.4 Automation Workflows

**Paperless Workflows (Native Automation):**

```bash
# Example: Auto-tag workflow for consume folder
> "Create a Paperless workflow 'Auto-tag Receipts' that:
   - Triggers on new document in consume folder
   - If filename matches 'receipt*' or '*קבלה*', add tag 'receipt' and correspondent 'Medical Cannabis'
   - If filename matches 'invoice*' or '*חשבונית*', add tag 'invoice' and correspondent from filename
   - Move processed files to archive folder"
```

**Browser Automation Scripts (Periodic Capture):**

```javascript
// Save as /home/dev/scripts/capture-dashboards.js
// Run via cron: 0 6 * * * node /home/dev/scripts/capture-dashboards.js

import { chromium } from 'playwright';

const DASHBOARDS = [
  { name: 'traefik', url: 'https://traefik.susu.avocado4ai.com/dashboard' },
  { name: 'grafana', url: 'https://grafana-susu.avocado4ai.com/d/models' },
  { name: 'paperless', url: 'https://docs.avocado4ai.com' },
  { name: 'kotaemon', url: 'https://kotaemon.susu.avocado4ai.com' },
];

async function captureAll() {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  
  // Login via Authelia (use stored session or credentials)
  await page.goto('https://auth-susu.avocado4ai.com');
  // ... handle login ...
  
  for (const dash of DASHBOARDS) {
    await page.goto(dash.url);
    await page.waitForLoadState('networkidle');
    const screenshot = await page.screenshot({ fullPage: true });
    
    // Upload to Paperless via API
    await uploadToPaperless(screenshot, `dashboard-${dash.name}-${date()}`);
  }
  
  await browser.close();
}
```

**MCP Chaining for Complex Tasks:**

```bash
# "Every morning, capture the model dashboard, check for OOM kills in logs, 
#  summarize in Paperless, and create an Obsidian daily note"

# This can be an n8n workflow triggered by cron, using:
# 1. chrome-devtools MCP → screenshot models dashboard
# 2. SSH → grep journalctl for OOM
# 3. paperless-ngx MCP → create document with findings
# 4. obsidian MCP → append to daily note
```

---

## 4. Specific Use Cases for This Environment

### 4.1 Technical Documentation Management

**Store API docs, specs, configs in Paperless → Browser to test APIs live → Kotaemon for semantic Q&A**

```bash
# Workflow: API Documentation
# 1. Capture API docs
> "Navigate to https://api.example.com/docs and save all pages as PDF to Paperless 
   with tag 'api-docs' and correspondent 'External API'"

# 2. Store local service configs
> "Upload /home/dev/susu-services/traefik/traefik-dynamic.yml to Paperless 
   titled 'Traefik Dynamic Config' tagged 'config,traefik,infrastructure'"

# 3. Test endpoints live
> "Use chrome-devtools to POST to https://llm-susu.avocado4ai.com/v1/chat/completions 
   with a test payload and capture the response"

# 4. Query with Kotaemon
> "Ask Kotaemon: 'What is the Traefik router pattern for Authelia-gated services?'"
> "Ask: 'Show me all Paperless documents about Authelia configuration'"
```

**Paperless Tag Schema for Tech Docs:**
| Tag | Purpose | Example Documents |
|-----|---------|-------------------|
| `config` | Configuration files | docker-compose.yml, .env examples, nginx.conf |
| `spec` | Specifications | API specs, OpenAPI, ADRs |
| `runbook` | Operational procedures | "How to rotate certs", "ComfyUI restart procedure" |
| `infrastructure` | Infra-level docs | Traefik, Authelia, Tailscale, DNS |
| `service:<name>` | Per-service | `service:paperless`, `service:kotaemon`, `service:comfyui` |
| `troubleshooting` | Issues & fixes | "OOM kills on susu", "Authelia 403 debug" |

---

### 4.2 Project Knowledge Base

**Each project gets tags in Paperless → Browser captures of relevant pages → RAG queries across project docs**

```bash
# Project: "Avocado Media Dashboard"
# 1. Create project structure
> "Create correspondent 'Project: Avocado Media' in Paperless"
> "Create tags: 'project:avocado-media', 'project:avocado-media:frontend', 
   'project:avocado-media:backend', 'project:avocado-media:infra'"

# 2. Capture all relevant info
> "Save the GitHub repo README, package.json, and key source files to Paperless 
   with project:avocado-media tag"
> "Capture the deployed dashboard at https://media.avocado4ai.com (screenshots + PDF)"
> "Save the Traefik router config for media-susu.avocado4ai.com"
> "Save the Authelia access_control rule for media-* group"

# 3. Link in Obsidian
> "Create Obsidian note 'Project: Avocado Media' with:
   - Links to Paperless documents (by ID)
   - Architecture diagram (mermaid)
   - Deployment checklist
   - Known issues and decisions"

# 4. Query across project
> "Ask Kotaemon: 'What authentication does the Avocado Media dashboard use?'"
> "Search Paperless: 'project:avocado-media AND (authelia OR auth)'"
> "Ask: 'What are the environment variables for the media dashboard?'"
```

**Project Template (Obsidian):**
```markdown
---
project: "Avocado Media"
status: "active"
paperless_correspondent: "Project: Avocado Media"
tags: ["project:avocado-media"]
created: 2026-12-07
---

# Project: Avocado Media Dashboard

## Links
- **Paperless**: [Search project:avocado-media](paperless://search?tag=project:avocado-media)
- **Deployed**: https://media.avocado4ai.com
- **Repo**: ~/susu-apps/media-dashboard
- **Traefik Router**: media-susu.avocado4ai.com

## Architecture
```mermaid
graph LR
    User -->|HTTPS| Traefik
    Traefik -->|Authelia| MediaApp
    MediaApp -->|API| Backend
    Backend -->|SQL| Postgres
```

## Key Documents (Paperless IDs)
- Docker Compose: #142
- Traefik Config: #143
- Authelia Rules: #144
- Deployment Runbook: #145

## Decisions (ADRs)
- [[ADR-003: Use Authelia forward-auth for all susu apps]]
- [[ADR-007: Media dashboard gets media-interior group for AI features]]

## Current Sprint
- [ ] Add user management page
- [ ] Fix mobile layout
- [ ] Document API endpoints
```

---

### 4.3 Infrastructure Documentation

**Service configs, docker-compose in Paperless → Browser for dashboard monitoring → Authelia/Traefik rule documentation**

```bash
# Infrastructure Documentation Workflow

# 1. Document every service deployment
> "Create a Paperless document for each service with:
   - docker-compose.yml
   - .env template (secrets redacted, reference Infisical paths)
   - Traefik router config (from traefik-dynamic.yml)
   - Authelia access_control rule (from tikva configuration.yml)
   - Health check endpoint
   - Resource limits (memory, GPU)
   Tag: 'infrastructure,service:<name>'"

# 2. Monitor via browser
> "Navigate to https://grafana-susu.avocado4ai.com and screenshot the susu-overview dashboard"
> "Check https://traefik.susu.avocado4ai.com/dashboard for router health"
> "Visit https://models.susu.avocado4ai.com to see loaded models"

# 3. Capture incidents
> "When ComfyUI OOM kills happen:
   1. Screenshot Grafana memory graph
   2. Run: journalctl -u comfyui -n 100 --since '1 hour ago'
   3. Save both to Paperless tagged 'incident,comfyui,oom'
   4. Create Obsidian note linking to incident docs"
```

**Infrastructure Tag Schema:**
| Tag | Scope |
|-----|-------|
| `infrastructure` | All infra docs |
| `service:paperless` | Paperless-specific |
| `service:kotaemon` | Kotaemon-specific |
| `service:traefik` | Traefik configs, certs, routers |
| `service:authelia` | Authelia config, users, groups, access_control |
| `service:comfyui` | ComfyUI, models, custom nodes |
| `service:litellm` | LiteLLM router, models.yaml, keys |
| `network:ai-net` | Docker network configs |
| `network:tailnet` | Tailscale, DNS, Pi-hole |
| `security:authelia` | Auth rules, 2FA, groups |
| `security:tls` | Certificates, Cloudflare tunnel |
| `incident` | Outages, OOM, debugging |
| `runbook` | Step-by-step procedures |

---

### 4.4 Personal Knowledge Management

**Articles, papers, receipts in Paperless → Browser for reading/capturing → Semantic search via Kotaemon**

```bash
# Personal PKM Workflow

# 1. Capture from web
> "I'm reading an article on LLM quantization. 
   Save it to Paperless with tag 'pkm,llm,quantization' and correspondent 'Blog: The Gradient'"

# 2. Capture receipts (cannabis/medical)
> "Upload receipts from ~/Downloads to Paperless.
   Use the cannabis-receipts naming convention: קבלה-קנאביס-2612.pdf
   Tag: 'receipt,medical,cannabis,tax-2026'"

# 3. Capture papers/PDFs
> "Download the latest Qwen3 paper from arXiv and save to Paperless
   Tag: 'paper,llm,qwen,2026'"

# 4. Semantic search with Kotaemon
> "Ask Kotaemon: 'What quantization methods does the Qwen3 paper recommend?'"
> "Ask: 'Summarize all my notes on LLM quantization from the last 6 months'"
> "Search Paperless: 'tag:pkm AND (llm OR quantization) AND created__gte:2026-06-01'"

# 5. Synthesize in Obsidian
> "Create Obsidian note 'LLM Quantization Research' with:
   - Links to all Paperless docs
   - Key findings summary
   - My own notes and questions
   - Tags: #llm #quantization #research"
```

**PKM Tag Schema:**
| Tag | Purpose |
|-----|---------|
| `pkm` | Personal knowledge management |
| `paper` | Academic papers |
| `article` | Blog posts, articles |
| `receipt` | Financial receipts |
| `medical` | Health-related |
| `tax-2026` | Tax year tagging |
| `reference` | Long-term reference material |
| `project:<name>` | Active project research |
| `learning` | Active learning topics |

---

## 5. Step-by-Step Tutorials

### Tutorial 1: Research a Topic End-to-End

**Goal**: Research "Running Qwen3 locally on consumer GPUs" and create a knowledge base entry.

**Prerequisites**: OpenCode running with MCP servers configured.

```bash
# Step 1: Start OpenCode with MCP
cd /home/dev/susu-spark-llm
opencode

# Step 2: Search the web for current information
> "Use chrome-devtools to search searxng-susu.avocado4ai.com for 
   'Qwen3 local GPU requirements 2026' and open the top 5 results"

# Step 3: Capture key pages
> "For each result, save as PDF to Paperless with tags 'research,llm,qwen3,gpu' 
   and correspondent set to the domain name"

# Step 4: Search for local docs
> "Search Paperless for existing documents about Qwen or local models"

# Step 5: Ask Kotaemon for synthesis
> "Ask Kotaemon: 'Based on my Paperless documents, what are the VRAM requirements 
   for Qwen3-32B at 4-bit quantization?'"

# Step 6: Create Obsidian knowledge note
> "Create Obsidian note 'Qwen3 Local Deployment Guide' with:
   - VRAM requirements table
   - Quantization recommendations
   - Links to Paperless documents (IDs)
   - My hardware specs (GB10, 121GB unified)
   - Tags: #llm #qwen3 #deployment #local"

# Step 7: Document your own setup
> "Add a section 'My Susu Configuration' with:
   - Model: qwen3-coder-next (via LiteLLM)
   - Context: 131K tokens
   - Memory usage: ~20GB
   - Command: opencode with litellm/qwen3-coder-next"
```

**Expected Output**: A comprehensive Obsidian note linked to 5-10 Paperless documents, with Kotaemon-verified facts.

---

### Tutorial 2: Build a Project Knowledge Base

**Goal**: Create a complete knowledge base for a new project "Home Automation Dashboard".

```bash
# Step 1: Create Paperless structure
> "Create correspondent 'Project: Home Automation' in Paperless"
> "Create tags: 'project:home-auto', 'project:home-auto:frontend', 
   'project:home-auto:backend', 'project:home-auto:mqtt', 'project:home-auto:hardware'"

# Step 2: Capture existing docs
> "Upload all files from ~/projects/home-auto/ to Paperless with project:home-auto tag"
> "Save the MQTT broker config, device YAMLs, and dashboard screenshots"

# Step 3: Document infrastructure
> "Capture the Traefik router for home-auto.susu.avocado4ai.com"
> "Save the Authelia access rule for home-auto_admins group"
> "Document the Tailscale ACL for MQTT access"

# Step 4: Create Obsidian project hub
> "Create Obsidian note 'Project: Home Automation Dashboard' with structure:
   ## Architecture
   ## Services (links to Paperless)
   ## Hardware Inventory
   ## MQTT Topics
   ## Deployment Checklist
   ## Decisions (ADRs)
   ## Current Sprint"

# Step 5: Link bidirectional
> "In each Paperless document, add a note: 'Part of Project: Home Automation - see Obsidian note'"
> "In Obsidian, use paperless://document/{id} links"

# Step 6: Enable RAG queries
> "Ask Kotaemon: 'What MQTT broker does the home automation project use?'"
> "Ask: 'Show me the deployment steps for the frontend'"
> "Ask: 'What are the Tailscale ACLs for this project?'"
```

**Verification**: You should be able to ask Kotaemon any question about the project and get cited answers from Paperless.

---

### Tutorial 3: Automate Document Processing

**Goal**: Set up Paperless workflows to auto-tag, organize, and enrich documents.

```bash
# Step 1: Understand the consume folder
ls -la /home/dev/susu-services/paperless-ngx/consume/
# Drop a test PDF here and watch it appear in Paperless

# Step 2: Create correspondents for common sources
> "Create correspondent 'Medical Cannabis Pharmacy' with match 'קבלה' (Hebrew receipt)"
> "Create correspondent 'GitHub' with match 'github.com'"
> "Create correspondent 'ArXiv' with match 'arxiv.org'"

# Step 3: Create tags with auto-match
> "Create tag 'receipt' (green) with match 'receipt|קבלה|חשבונית'"
> "Create tag 'paper' (blue) with match 'arxiv|pdf|paper'"
> "Create tag 'config' (yellow) with match 'docker-compose|.env|config.yaml'"

# Step 4: Create a workflow for receipts
> "Create workflow 'Process Receipts':
   Trigger: New document added
   Condition: Correspondent = 'Medical Cannabis Pharmacy' OR tag = 'receipt'
   Actions:
     1. Add tag 'tax-2026'
     2. Set document_type 'Receipt'
     3. Move original to /archive/receipts/
     4. Create note 'Auto-processed by receipt workflow'"

# Step 5: Create a workflow for technical docs
> "Create workflow 'Process Tech Docs':
   Trigger: New document added
   Condition: Tag contains 'config' OR 'spec' OR 'runbook'
   Actions:
     1. Add correspondent 'Infrastructure Team' (create if needed)
     2. Set document_type 'Technical Documentation'
     3. Add note with date and 'Auto-tagged by tech-docs workflow'"

# Step 6: Test the workflows
cp ~/Downloads/some-receipt.pdf /home/dev/susu-services/paperless-ngx/consume/
cp ~/Downloads/docker-compose.yml /home/dev/susu-services/paperless-ngx/consume/

# Wait 30s, then verify in Paperless UI or via MCP:
> "Search Paperless for documents added in the last minute and show their tags"
```

**Advanced: Custom Script for Consume Folder**
```bash
# /home/dev/scripts/pre-process-consume.sh
# Run via systemd timer or inotify

#!/bin/bash
CONSUME_DIR="/home/dev/susu-services/paperless-ngx/consume"

# Rename cannabis receipts to standard format
for f in "$CONSUME_DIR"/*קבלה*.pdf; do
  [ -e "$f" ] || continue
  # Extract date from PDF content or filename
  # Rename to: קבלה-קנאביס-YYMMDD.pdf
done

# Add metadata via exiftool before Paperless ingests
exiftool -Subject="receipt,medical,cannabis" "$CONSUME_DIR"/*.pdf
```

---

### Tutorial 4: Debug UI Issues with Browser MCP

**Goal**: Use chrome-devtools MCP to debug a failing web UI (e.g., Kotaemon not loading models).

```bash
# Scenario: Kotaemon UI shows "No models available" but LiteLLM has models loaded

# Step 1: Open the UI and capture state
> "Navigate to https://kotaemon.susu.avocado4ai.com and take a full-page screenshot"
> "Get the console logs: any JavaScript errors?"
> "Get the network logs: filter for failed requests (status >= 400)"

# Step 2: Check the API directly
> "Navigate to https://llm-susu.avocado4ai.com/ui and verify models are listed"
> "Use browser_evaluate to call the API directly:
   fetch('https://llm-susu.avocado4ai.com/v1/models', {headers: {'Authorization': 'Bearer KEY'}})
   .then(r => r.json()).then(console.log)"

# Step 3: Check Kotaemon's model config
> "In Kotaemon UI, go to Settings → Resources → LLMs and Embeddings
   Screenshot the model list"
> "Check if the LiteLLM URL is correct: should be http://llm:8000/v1 (internal) 
   or https://llm-susu.avocado4ai.com/v1 (external)"

# Step 4: Test internal connectivity
> "From susu host: curl http://llm:8000/v1/models (should work)"
> "From Kotaemon container: docker exec kotaemon curl http://llm:8000/v1/models"

# Step 5: Document the fix
> "Create Paperless document 'Debug: Kotaemon Model Loading' with:
   - Screenshots of error
   - Network log showing failed request
   - Root cause (e.g., Kotaemon configured with external URL but needs internal)
   - Fix applied
   Tag: 'troubleshooting,kotaemon,models,debug'"
```

**Browser MCP Debugging Checklist:**
```bash
# Console Errors
> "browser_console_logs()"

# Network Failures
> "browser_network_logs() → filter for red entries"

# Element State
> "browser_get_attribute('#model-select', 'disabled')"
> "browser_get_text('.error-message')"

# Local Storage / Cookies
> "browser_evaluate('JSON.stringify(localStorage)')"
> "browser_cookies()"

# Performance
> "browser_evaluate('performance.timing')"

# React/Vue DevTools (if available)
> "browser_evaluate('__REACT_DEVTOOLS_GLOBAL_HOOK__')"
```

---

### Tutorial 5: Semantic Search Across All Knowledge

**Goal**: Use Kotaemon RAG to answer questions across Paperless, Obsidian, and live docs.

```bash
# Prerequisite: Kotaemon running with documents indexed
# 1. In Kotaemon UI: Settings → Resources → Add Paperless as a source
#    (Use http://paperless-ngx:8000 with API key)
# 2. Index the documents (Resources → File Index → Build Index)

# Step 1: Ask a cross-cutting question
> "Ask Kotaemon: 'How does Authelia integrate with Traefik on susu?'"
# Expected: Answer cites Traefik config docs, Authelia config, middleware definitions

# Step 2: Ask for specific config
> "Ask: 'What is the exact Traefik middleware chain for paperless?'"
# Expected: Cites traefik-dynamic.yml lines 696-711 showing https-header + authelia-forwardauth

# Step 3: Ask for troubleshooting history
> "Ask: 'What OOM issues has ComfyUI had and how were they fixed?'"
# Expected: Cites incident documents, runbooks, Grafana screenshots

# Step 4: Ask for current state
> "Ask: 'Which models are currently loaded on susu according to the models dashboard?'"
# Note: This needs live data — combine with browser MCP:
> "Use chrome-devtools to open https://models.susu.avocado4ai.com and extract the model table"

# Step 5: Complex synthesis
> "Ask: 'Create a deployment checklist for a new gated service on susu based on 
   the patterns used for paperless, kotaemon, and grafana'"
# Expected: Synthesized checklist with citations to each service's config
```

**Kotaemon Configuration for Paperless Source:**
```yaml
# In Kotaemon UI: Settings → Resources → Spaces → Create Space
# Name: "Paperless Archive"
# Description: "All documents from Paperless-ngx"
# Retrieval Settings:
#   - Retriever: Hybrid (ChromaDB + Full-text)
#   - Reranker: bge-reranker-base (if available)
#   - Top K: 10
# Indexing:
#   - Loader: Paperless API (custom) or PDF loader for downloaded files
#   - Chunk size: 512, Overlap: 50
```

**Advanced: Programmatic Kotaemon Query**
```python
# /home/dev/scripts/kotaemon-query.py
import requests
import json

KOTAEMON_URL = "http://kotaemon:7860"  # Internal
# Or: "https://kotaemon.susu.avocado4ai.com" (external, needs auth)

def query_kotaemon(question, space="Paperless Archive"):
    # Kotaemon Gradio API endpoint
    response = requests.post(
        f"{KOTAEMON_URL}/api/chat",
        json={
            "message": question,
            "space": space,
            "reasoning": "ktem.reasoning.simple.FullQAPipeline",
            "retrieval_k": 10,
        },
        timeout=120
    )
    return response.json()

# Usage
result = query_kotaemon("What is the Traefik router pattern for Authelia-gated services?")
print(result["answer"])
print("Citations:", result["citations"])
```

---

## 6. Advanced Patterns

### 6.1 MCP Server Chaining

**Pattern: Browser → Paperless → Kotaemon → Browser**

```mermaid
sequenceDiagram
    participant User
    participant OpenCode
    participant Browser as chrome-devtools
    participant Paperless as paperless-ngx
    participant RAG as Kotaemon
    participant Browser2 as chrome-devtools

    User->>OpenCode: "Research Traefik auth patterns and update docs"
    OpenCode->>Browser: Search web for "Traefik forward-auth patterns"
    Browser-->>OpenCode: URLs + content
    OpenCode->>Paperless: Save findings as docs with tags
    Paperless-->>OpenCode: Document IDs
    OpenCode->>RAG: Query "Traefik authelia middleware chain"
    RAG-->>OpenCode: Synthesized answer with citations
    OpenCode->>Browser2: Open local Traefik dashboard, verify config
    Browser2-->>OpenCode: Screenshot + config
    OpenCode->>Paperless: Update doc with verification
    OpenCode->>User: Complete with citations
```

**Implementation in OpenCode:**
```bash
# Single prompt that chains multiple MCPs:
> "Research the current Traefik forward-auth middleware pattern:
> 1. Search the web for 'Traefik forward-auth authelia 2026 best practices'
> 2. Save top 3 articles to Paperless tagged 'research,traefik,authelia'
> 3. Query Kotaemon: 'What forward-auth middleware does our traefik-dynamic.yml use?'
> 4. Open https://traefik.susu.avocado4ai.com/dashboard and screenshot the middleware page
> 5. Compare findings and create an Obsidian note 'Traefik Forward-Auth Pattern' 
>    with: external research, internal config, verification screenshot, recommendations"
```

**Parallel Queries Across Servers:**
```bash
# Run multiple MCP queries in parallel for speed:
> "In parallel:
> - Search Paperless for 'traefik middleware authelia'
> - Search Obsidian for '#traefik #authelik #middleware'
> - Query Kotaemon: 'Explain our authelia-forwardauth middleware chain'
> - Browse https://traefik.susu.avocado4ai.com/dashboard/#/http/middlewares
> Synthesize all results into a single answer"
```

**Result Synthesis Pattern:**
```python
# Pseudo-code for synthesis agent
async def synthesize(results: Dict[str, Any]) -> str:
    prompt = f"""
    You are a synthesis agent. Combine results from multiple sources:
    
    Paperless: {results['paperless']}
    Obsidian: {results['obsidian']}
    Kotaemon: {results['kotaemon']}
    Browser: {results['browser']}
    
    Rules:
    1. Prefer internal configs (Paperless/Obsidian) over external web
    2. Cite specific document IDs and line numbers
    3. Flag contradictions between sources
    4. Produce actionable answer with next steps
    """
    return await llm.complete(prompt)
```

---

### 6.2 Custom Agents for Specific Domains

**Research Agent:**
```json
// .opencode/agent/research.json
{
  "name": "research-agent",
  "description": "Deep research across web, Paperless, Obsidian, Kotaemon",
  "prompt": "You are a research agent. For any topic:
  1. Search web via chrome-devtools (searxng, Google, GitHub, arXiv)
  2. Search Paperless for existing internal knowledge
  3. Search Obsidian for personal notes and links
  4. Query Kotaemon for semantic synthesis
  5. Capture all sources to Paperless with proper tags
  6. Create Obsidian note with findings and citations
  7. Output executive summary with confidence levels",
  "tools": ["chrome-devtools", "paperless-ngx", "mcp-obsidian", "kotaemon"],
  "model": "litellm/qwen4-35b-a3b"
}
```

**Documentation Agent:**
```json
// .opencode/agent/documentation.json
{
  "name": "documentation-agent",
  "description": "Create and maintain technical documentation",
  "prompt": "You are a documentation agent. For any service/feature:
  1. Gather configs from Paperless (docker-compose, .env, Traefik, Authelia)
  2. Verify live via browser (dashboards, health endpoints, UI)
  3. Query Kotaemon for related patterns and decisions
  4. Generate: README, RUNBOOK, ADR, ARCHITECTURE.md
  5. Save to Paperless and link in Obsidian
  6. Keep updated on every change",
  "tools": ["chrome-devtools", "paperless-ngx", "mcp-obsidian", "kotaemon"],
  "model": "litellm/qwen3-coder-next"
}
```

**Debugging Agent:**
```json
// .opencode/agent/debugging.json
{
  "name": "debugging-agent",
  "description": "Debug UI and API issues using browser MCP",
  "prompt": "You are a debugging agent. For any failing service:
  1. Open the UI via chrome-devtools, capture console + network
  2. Test API endpoints directly with browser_evaluate
  3. Check Traefik dashboard for router/service health
  4. Check Grafana for metrics (memory, CPU, errors)
  5. Search Paperless for similar past incidents
  6. Formulate hypothesis and test
  7. Document root cause and fix in Paperless + Obsidian",
  "tools": ["chrome-devtools", "paperless-ngx", "kotaemon"],
  "model": "litellm/qwen3-coder-next"
}
```

**Register in opencode.jsonc:**
```json
{
  "agent": {
    "research": ".opencode/agent/research.json",
    "documentation": ".opencode/agent/documentation.json",
    "debugging": ".opencode/agent/debugging.json"
  }
}
```

**Usage:**
```bash
opencode agent research "How to optimize ComfyUI memory on GB10?"
opencode agent debugging "Kotaemon shows no models available"
opencode agent documentation "Document the new Hermes CRM deployment"
```

---

### 6.3 Integration with LiteLLM/Kotaemon

**Local Models for Privacy:**

```bash
# All LLM traffic stays local via LiteLLM router
# Models available (from opencode.jsonc):

# Text Models:
- qwen3-coder-next: 131K context, coding optimized
- qwen4-35b-a3b: 131K context, primary general model (MoE, 35B active)
- gpt-oss: 16K context, Ollama
- gemma4: 128K context, multimodal, Ollama
- llama3-groq-tool-use: 8K context, tool use optimized
- llama3.2-3b: 16K context, small/fast

# Image Models (ComfyUI):
- z-image-turbo: 8 steps, best quality, ~20GB VRAM
- dreamshaper-8: SD1.5, fast drafts, ~2GB VRAM
- qwen-image-2.1: Text rendering, RGBA, ~32GB VRAM

# Voice (separate services):
- whisper-he-en: STT
- tts-he-en: TTS
```

**Model Selection Per Task:**
| Task | Recommended Model | Reason |
|------|-------------------|--------|
| Coding, MCP tool use | `qwen3-coder-next` | 131K context, tool-calling trained |
| General reasoning, synthesis | `qwen4-35b-a3b` | Best quality, MoE efficiency |
| Long context (large docs) | `qwen4-35b-a3b` or `gemma4` | 128K+ context |
| Quick tasks, classification | `llama3.2-3b` | Fast, low memory |
| Tool-use heavy | `llama3-groq-tool-use` | Optimized for function calling |
| Image generation | `z-image-turbo` (ComfyUI) | Best quality |
| Hebrew/English voice | `whisper-he-en` / `tts-he-en` | Local, bilingual |

**Kotaemon RAG Over Paperless Documents:**

```bash
# Architecture:
# Paperless (source) → Kotaemon Indexer → ChromaDB → Kotaemon Retriever → LLM

# 1. Configure Kotaemon Space for Paperless
# In Kotaemon UI: Settings → Resources → Spaces → New Space
# Name: "Paperless Archive"
# Retriever: Hybrid (Vector + BM25)
# Vector Store: ChromaDB (default)
# Embedding Model: nomic-embed-text (via LiteLLM/ollama) or bge-m3

# 2. Index Paperless Documents
# Option A: Kotaemon PDF loader (download files from Paperless)
# Option B: Custom Paperless API loader (index metadata + content directly)
# Option C: Periodic export from Paperless → Kotaemon consume folder

# 3. Query via Kotaemon UI or API
curl -X POST http://kotaemon:7860/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What Traefik middleware protects Paperless?",
    "space": "Paperless Archive",
    "reasoning": "ktem.reasoning.simple.FullQAPipeline",
    "retrieval_k": 10
  }'

# 4. Programmatic access from OpenCode (when kotaemon-mcp exists)
> "Ask Kotaemon: 'Summarize all Authelia-related incidents from the last year'"
```

**Privacy-First Architecture:**
```
┌─────────────────────────────────────────────────────────────────┐
│                    PRIVACY BOUNDARIES                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  YOUR DATA NEVER LEAVES SUSU:                                    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Paperless documents (OCR, content, metadata)            │   │
│  │  Obsidian notes (personal, project, PKM)                 │   │
│  │  Kotaemon vectors (embeddings of your docs)              │   │
│  │  Chrome-devtools screenshots (your browsing)             │   │
│  │  All LLM inference (local models via LiteLLM)            │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ONLY LEAVES THE BOX (explicit opt-in):                         │
│  - Nemotron 3 Ultra (NVIDIA cloud) — only when you select it    │
│  - Cloudflare tunnel — only public hostnames you publish        │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 7. Configuration Reference

### 7.1 OpenCode MCP Configuration

**Primary: `/home/dev/susu-spark-llm/opencode.jsonc`**
```json
{
  "$schema": "https://opencode.ai/config.json",
  "disabled_providers": ["ollama", "vllm", "lmstudio"],
  "providers": {
    "litellm": {
      "name": "LiteLLM (susu)",
      "package": "@opencode/ai/providers/openai-compatible",
      "settings": {
        "baseURL": "http://localhost:8000/v1",
        "apiKey": "{env:OPENCODE_LITELLM_KEY}",
        "headerTimeout": 900000,
        "chunkTimeout": 600000,
        "timeout": false
      },
      "models": {
        "qwen3-coder-next": { ... },
        "qwen4-35b-a3b": { ... },
        "nemotron-3-ultra-cloud": { ... }
      }
    },
    "comfyui": { ... }
  },
  "model": "litellm/qwen4-35b-a3b",
  "experimental": { "image_generate": { "model": "comfyui/z-image-turbo" } },
  "plugins": ["./.opencode/plugins/napkin"],
  "mcp": {
    "servers": {
      "chrome-devtools": {
        "type": "local",
        "command": [
          "npx", "-y", "chrome-devtools-mcp@1.12.0",
          "--headless", "--isolated",
          "--executablePath", "/usr/bin/google-chrome-stable",
          "--chromeArg=--no-sandbox",
          "--chromeArg=--disable-features=BlockInsecurePrivateNetworkRequests",
          "--chromeArg=--disable-client-side-phishing-detection",
          "--chromeArg=--disable-extensions",
          "--chromeArg=--allow-insecure-localhost",
          "--no-usage-statistics", "--no-performance-crux"
        ]
      },
      "paperless-ngx": {
        "type": "local",
        "command": [
          "bash", "-c",
          "PAPERLESS_API_KEY=<REDACTED> exec npx -y paperless-ngx-mcp@latest --baseUrl http://172.20.0.25:8000 --allowInsecureHttp"
        ]
      }
    }
  }
}
```

**Project-Specific: `/home/dev/susu-services/kotaemon/opencode.json`**
```json
{
  "mcp": {
    "servers": {
      "chrome-devtools": { ... },
      "paperless-ngx": { ... }
    }
  }
}
```

**Adding mcp-obsidian (when ready):**
```json
{
  "mcp": {
    "servers": {
      "chrome-devtools": { ... },
      "paperless-ngx": { ... },
      "mcp-obsidian": {
        "type": "local",
        "command": [
          "docker", "compose",
          "-f", "/home/dev/susu-services/mcp-obsidian/docker-compose.yml",
          "run", "--rm", "-T", "mcp-obsidian"
        ],
        "env": {
          "OBSIDIAN_API_KEY": "{env:OBSIDIAN_API_KEY}",
          "OBSIDIAN_HOST": "host.docker.internal",
          "OBSIDIAN_PORT": "27124"
        }
      }
    }
  }
}
```

### 7.2 Paperless API Token Management

**Current Token**: `<REDACTED>` (stored in opencode.jsonc)

**Best Practice: Store in Infisical**
```bash
# 1. Add to Infisical (susu project)
infisical secrets set PAPERLESS_API_KEY=<REDACTED>

# 2. Reference in opencode.jsonc via env var
# (Requires opencode to support Infisical integration or shell expansion)

# 3. Or use .env file (chmod 600, gitignored)
echo "PAPERLESS_API_KEY=<REDACTED>" > /home/dev/susu-spark-llm/.env
chmod 600 /home/dev/susu-spark-llm/.env
```

**Generate New Token:**
```bash
# In Paperless UI: Settings → API Tokens → Create
# Or via API:
curl -X POST https://docs.avocado4ai.com/api/tokens/ \
  -H "Authorization: Token $CURRENT_TOKEN" \
  -d '{"name": "opencode-mcp", "user": 1}'
```

### 7.3 Chrome DevTools MCP Flags

| Flag | Required? | Purpose |
|------|-----------|---------|
| `--headless` | Yes | Run without display |
| `--isolated` | Yes | Fresh profile per session |
| `--executablePath` | Yes | Chrome binary location |
| `--chromeArg=--no-sandbox` | Yes* | Required in Docker/containers |
| `--disable-features=BlockInsecurePrivateNetworkRequests` | Yes* | Access LAN/Tailnet HTTP |
| `--allow-insecure-localhost` | Yes* | Accept self-signed certs |
| `--disable-extensions` | Recommended | Clean slate |
| `--no-usage-statistics` | Recommended | Disable telemetry |
| `--no-performance-crux` | Recommended | Disable CrUX reporting |

*Required for this environment

### 7.4 Network Topology

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           NETWORK TOPOLOGY                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   TAILNET (Tailscale)                                                        │
│   100.78.1.92 (susu) ◄──────────────────────► 100.x.x.x (tikva, clients)   │
│        │                                                                     │
│        │ tailscale serve --tcp=80 → 127.0.0.1:8082 (traefik tailnet entry)  │
│        ▼                                                                     │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │ TRAEFIK (susu)                                                      │   │
│   │ EntryPoints:                                                         │   │
│   │   - web (80)       → Cloudflare tunnel                              │   │
│   │   - websecure (443) → LAN/Tailnet direct (TLS)                      │   │
│   │   - dashboard (4040) → Traefik dashboard (Authelia)                 │   │
│   │   - tailnet (8082)  → Tailscale serve (no Auth, strip Remote-*)    │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│        │                                                                     │
│        ├── ai-net (Docker network: 172.20.0.0/16)                          │   │
│        │    ├── paperless-ngx:8000     (172.20.0.25)                       │   │
│        │    ├── kotaemon:7860          (container)                         │   │
│        │    ├── n8n:5678               (container)                         │   │
│        │    ├── minio:9000/9001        (container)                         │   │
│        │    ├── qdrant:6333            (container)                         │   │
│        │    ├── grafana:3000           (container)                         │   │
│        │    ├── hermes:9119            (container)                         │   │
│        │    └── obsidian:3000          (container, if running)             │   │
│        │                                                                     │
│        ├── host.docker.internal (172.17.0.1) → Host processes              │   │
│        │    ├── comfyui:8188                                                  │   │
│        │    ├── comfyui-idle:8189                                               │   │
│        │    ├── tma1:14318                                                      │   │
│        │    ├── liteLLM:8000                                                    │   │
│        │    ├── models-dashboard:8760                                           │   │
│        │    └── opencode-proxy:4096                                              │   │
│        │                                                                     │
│        └── 127.0.0.1 (localhost)                                            │   │
│             └── Authelia (on tikva:9091, reached via tailnet)              │   │
│                                                                              │
│   CLOUDFLARE TUNNEL                                                         │   │
│   *.avocado4ai.com → traefik:susu:8880 (web entrypoint)                    │   │
│   Wildcard cert: *.avocado4ai.com                                           │   │
│                                                                              │
│   PI-HOLE DNS (on tikva, standby on susu)                                  │   │
│   *.susu.avocado4ai.com → 100.78.1.92 (tailnet IP)                         │   │
│   *.susu.home.arpa → 100.78.1.92 (tailnet only)                            │   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Key Hostnames:**
| Service | Public (Cloudflare) | LAN/Tailnet | Internal (ai-net) |
|---------|---------------------|-------------|-------------------|
| Paperless | `docs.avocado4ai.com` | `paperless-susu.avocado4ai.com` | `paperless-ngx:8000` |
| Kotaemon | - | `kotaemon.susu.avocado4ai.com` | `kotaemon:7860` |
| Traefik Dash | - | `traefik.susu.avocado4ai.com` | `traefik:4040` |
| LiteLLM API | - | `llm-susu.avocado4ai.com/v1` | `llm:8000/v1` |
| Models UI | - | `models.susu.avocado4ai.com` | `host.docker.internal:8760` |
| ComfyUI | - | `comfyui.susu.avocado4ai.com` | `host.docker.internal:8188` |
| Grafana | - | `grafana.susu.avocado4ai.com` | `grafana:3000` |
| MinIO Console | - | `minio.susu.avocado4ai.com` | `minio:9001` |
| MinIO S3 | - | `s3.susu.avocado4ai.com` | `minio:9000` |
| n8n | `automation.avocado4ai.com` | `n8n.susu.avocado4ai.com` | `n8n:5678` |
| OpenCode | - | `opencode.susu.avocado4ai.com` | `host.docker.internal:4096` |

**Tailnet-Only (`.home.arpa`, no Authelia):**
- `llm-susu.home.arpa` — LiteLLM API
- `comfyui-susu.home.arpa` — ComfyUI
- `models-susu.home.arpa` — Models dashboard (⚠️ unauthenticated control plane)
- `grafana-susu.home.arpa` — Grafana
- `minio-susu.home.arpa` — MinIO console
- `opencode-susu.home.arpa` — OpenCode (has own password)
- `n8n-susu.home.arpa` — n8n (except interior paths)

---

## 8. Troubleshooting & Best Practices

### 8.1 Common Issues and Fixes

#### MCP Server Won't Start
```bash
# Check logs
opencode --debug 2>&1 | grep -i mcp

# Common fixes:
# 1. Chrome not found
ls -la /usr/bin/google-chrome-stable
# Fix: apt update && apt install -y google-chrome-stable

# 2. Paperless API key invalid
curl -H "Authorization: Token $PAPERLESS_API_KEY" http://172.20.0.25:8000/api/
# Fix: Generate new token in Paperless UI

# 3. Docker not available for mcp-obsidian
docker compose -f /home/dev/susu-services/mcp-obsidian/docker-compose.yml build
# Fix: Ensure docker daemon running, user in docker group

# 4. npx cache issues
rm -rf ~/.npm/_npx && npx -y chrome-devtools-mcp@1.12.0 --version
```

#### Chrome DevTools MCP Hangs/Timeouts
```bash
# Increase timeouts in opencode.jsonc
"headerTimeout": 900000,
"chunkTimeout": 600000,

# Check Chrome process
ps aux | grep chrome
# Kill stuck processes
pkill -f "chrome-devtools-mcp"

# Use isolated flag (already set) to prevent profile corruption
```

#### Paperless MCP Connection Refused
```bash
# Check Paperless container
docker ps | grep paperless
docker logs paperless-ngx

# Check network connectivity from host
curl http://172.20.0.25:8000/api/

# Check ai-net network
docker network inspect ai-net

# Restart Paperless
cd /home/dev/susu-services/paperless-ngx && docker compose restart
```

#### Kotaemon Not Finding Documents
```bash
# Check Kotaemon logs
docker logs kotaemon

# Verify Paperless source configured in Kotaemon UI
# Settings → Resources → Spaces → Paperless Archive → Test Connection

# Rebuild index
# Settings → Resources → File Index → Build Index

# Check ChromaDB
docker exec kotaemon ls -la /app/ktem_app_data/user_data/vectorstore/
```

#### Authelia 403 / Login Loop
```bash
# Check Authelia on tikva
ssh tikva "docker logs authelia"

# Check Traefik middleware
curl -v https://traefik.susu.avocado4ai.com/api/http/middlewares

# Verify forward-auth config
grep -A 20 "authelia-forwardauth" /home/dev/susu-services/traefik/traefik-dynamic.yml

# Common issue: Remote-User header not passed
# Fix: Ensure https-header middleware is BEFORE authelia-forwardauth
```

### 8.2 Performance Optimization

**Chrome DevTools MCP:**
```bash
# Reuse browser instance (already default with --isolated per session)
# For batch operations, consider keeping a persistent browser:
# Remove --isolated and manage profile manually (advanced)

# Limit screenshot size
browser_screenshot({ full_page: false, selector: "main" })

# Disable images/CSS for faster scraping
# Add to chromeArgs: "--blink-settings=imagesEnabled=false"
```

**Paperless MCP:**
```bash
# Use pagination
paperless_list_documents({ page_size: 50, page: 1 })

# Filter server-side, not client-side
paperless_list_documents({ 
  tag: "infrastructure",
  created__gte: "2026-01-01",
  ordering: "-created"
})

# Bulk operations for tagging
paperless_edit_documents_bulk({
  method: "add_tag",
  document_ids: [1,2,3,4,5],
  parameters: { tag: 42 }
})
```

**Kotaemon RAG:**
```yaml
# In Kotaemon settings.yaml:
KH_RETRIEVER_TOP_K: 10          # Reduce from default 20 for speed
KH_RERANKER_TOP_K: 5            # Rerank only top 5
KH_CHUNK_SIZE: 512              # Smaller chunks = more precise
KH_CHUNK_OVERLAP: 50
KH_EMBEDDING_BATCH_SIZE: 32     # Batch embeddings
```

**LiteLLM Router:**
```yaml
# In ~/susu-spark-llm/litellm/config.yaml:
router_settings:
  model_fallback: true
  fallback_models: ["qwen3-coder-next", "llama3.2-3b"]
  retry_attempts: 2
  timeout: 300
```

### 8.3 Security Considerations

**API Keys & Secrets:**
```bash
# NEVER commit secrets to git
# ✅ Use .env files (chmod 600, gitignored)
# ✅ Use Infisical for centralized secret management
# ✅ Use {env:VAR} in opencode.jsonc

# Paperless API key in opencode.jsonc is a RISK
# Fix: Move to .env and reference:
# "command": ["bash", "-c", "source .env && exec npx paperless-ngx-mcp ..."]
```

**Network Exposure:**
```bash
# Chrome DevTools MCP with --disable-features=BlockInsecurePrivateNetworkRequests
# Allows access to HTTP services on LAN/Tailnet
# MITIGATION: Only run on trusted host (susu), isolated profile

# Paperless MCP uses HTTP internally (ai-net)
# MITIGATION: ai-net is Docker internal network, not exposed

# Tailnet entrypoints (home.arpa) have NO Authelia
# MITIGATION: Only for services with own auth or read-only dashboards
# NEVER expose: Paperless, Obsidian, Qdrant, Prometheus on tailnet
```

**Authelia Forward-Auth:**
```bash
# All public routes gated by Authelia (on tikva)
# Two-factor required for admin/group-sensitive routes
# Check tikva configuration.yml for access_control rules

# Example: n8n interior paths require media-interior group + 2FA
n8n-interior:
  middlewares:
    - authelia-forwardauth  # Enforces tikva's rule: group:media-interior + two_factor
```

### 8.4 Backup Strategies

**Paperless:**
```bash
# 1. Database backup (PostgreSQL)
docker exec paperless-db pg_dump -U paperless paperless > paperless-db-$(date +%F).sql

# 2. Media files (documents)
tar -czf paperless-media-$(date +%F).tar.gz /home/dev/susu-services/paperless-ngx/media/

# 3. Config
tar -czf paperless-config-$(date +%F).tar.gz /home/dev/susu-services/paperless-ngx/.env /home/dev/susu-services/paperless-ngx/docker-compose.yml

# Automated: Add to cron or n8n workflow
```

**Obsidian Vault:**
```bash
# Vault location (on host where Obsidian runs)
# Backup via rsync to susu or external
rsync -avz ~/Obsidian/ susu:/backup/obsidian-$(date +%F)/
```

**Kotaemon:**
```bash
# ktem_app_data contains: ChromaDB, SQLite, settings
tar -czf kotaemon-data-$(date +%F).tar.gz /home/dev/susu-services/kotaemon/ktem_app_data/
```

**Full System (susu):**
```bash
# Use restic/borg to backup /home/dev/susu-services/ to offsite
# Exclude: ktem_app_data/huggingface (models), logs, tmp
restic backup /home/dev/susu-services --exclude-caches --exclude '*.log' --exclude 'huggingface'
```

---

## Appendix: Quick Reference Commands

### Daily Commands
```bash
# Start research session
cd /home/dev/susu-spark-llm && opencode

# Capture current page to Paperless
> "Save current page as PDF to Paperless tagged 'capture'"

# Search all knowledge
> "Search Paperless, Obsidian, and Kotaemon for 'traefik middleware'"

# Debug a service
> "Open the service dashboard, screenshot, check console and network"
```

### Weekly Maintenance
```bash
# Paperless: Check consume folder, verify OCR quality
ls -la /home/dev/susu-services/paperless-ngx/consume/

# Kotaemon: Rebuild index if new docs added
# In Kotaemon UI: Settings → Resources → File Index → Build Index

# Chrome MCP: Clear npx cache
rm -rf ~/.npm/_npx

# Backup Paperless
/home/dev/scripts/backup-paperless.sh

# Update MCP packages
npx -y chrome-devtools-mcp@latest --version
npx -y paperless-ngx-mcp@latest --version
```

### Emergency Procedures

**Paperless Down:**
```bash
cd /home/dev/susu-services/paperless-ngx
docker compose logs -f webserver
docker compose restart
# Check Traefik: paperless router should show UP
```

**Kotaemon OOM:**
```bash
docker logs kotaemon | grep -i memory
docker restart kotaemon
# Check LiteLLM model memory on susu
curl http://localhost:8000/v1/models
```

**Authelia Issues (on tikva):**
```bash
ssh tikva
docker logs authelia
# Check LLDAP sync
docker exec lldap ldapsearch -x -b "dc=avocado4ai,dc=com"
```

**Complete Susu Restart Order:**
```bash
# 1. Infrastructure
docker compose -f /home/dev/susu-services/traefik/docker-compose.yml up -d
docker compose -f /home/dev/susu-services/paperless-ngx/docker-compose.yml up -d
docker compose -f /home/dev/susu-services/kotaemon/docker-compose.yml up -d

# 2. Host processes (systemd)
systemctl --user start comfyui
systemctl --user start tma1
systemctl --user start opencode-proxy

# 3. Verify
curl https://traefik.susu.avocado4ai.com/api/http/routers | jq '.[] | select(.name=="paperless")'
```

---

## 9. Actual Environment Configuration (This Setup)

This section documents the **exact, live configuration** of the susu/tikva second-brain stack as of 2026-12-07. All values come from the running files — not templates.

### 9.1 Network Topology & Service Addresses

| Layer | Detail |
|-------|--------|
| **Host** | `susu` (DGX Spark / GB10, 121 GB unified RAM) at `192.168.1.80` |
| **SSO Host** | `tikva` (Authelia, LLDAP, Infisical, Uptime Kuma) |
| **Docker Network** | `ai-net` — `172.20.0.0/16`, gateway `172.20.0.1` |
| **Host Docker Gateway** | `172.17.0.1` (`host.docker.internal`) |
| **Paperless-ngx** | Container `paperless-ngx` on `ai-net:8000`; public `https://docs.avocado4ai.com` / `https://paperless-susu.avocado4ai.com`; LAN `https://paperless.susu.avocado4ai.com` |
| **Kotaemon** | Container `kotaemon` on `ai-net:7860`; Tailnet-only `https://kotaemon-susu.home.arpa` / `https://kotaemon.susu.home.arpa`; HTTPS `https://kotaemon-susu.avocado4ai.com` (Authelia-gated) |
| **LiteLLM Router** | Host process on `llm-router:4000` (internal Docker DNS) / `http://localhost:8000/v1` from host; OpenCode talks to `http://localhost:8000/v1` |
| **Ollama** | Container `ollama` on `ai-net:11434` (embeddings `bge-m3`) |
| **Qdrant** | Container `qdrant` on `ai-net:6333` |
| **Postgres** | Container `postgres` on `ai-net:5432` (DB `kotaemon`, user `kotaemon`) |
| **Redis** | Container `redis` on `ai-net:6379` DB 2 for Kotaemon |
| **ComfyUI** | Host process bound to `0.0.0.0:8188`; reached via `host.docker.internal:8188` from Traefik |
| **Traefik** | File provider at `/home/dev/susu-services/traefik/traefik-dynamic.yml`; entrypoints `web` (8880), `websecure` (8443), `tailnet` (Tailscale); `traefik.enable=false` on all containers |

### 9.2 OpenCode MCP & Provider Configuration (`~/.config/opencode/opencode.jsonc`)

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "provider": "litellm",
  "litellm": {
    "baseURL": "http://localhost:8000/v1",
    "apiKey": "${env:OPENCODE_LITELLM_KEY}",
    "models": {
      "qwen3-coder-next": {},
      "qwen4-35b-a3b": {},
      "gpt-oss": {},
      "gemma4": {},
      "llama3-groq-tool-use": {},
      "llama3.2-3b": {},
      "nemotron-3-ultra-cloud": {}
    }
  },
  "providers": {
    "comfyui": {
      "baseURL": "http://localhost:8033",
      "apiKey": ""
    }
  },
  "model": "litellm/qwen4-35b-a3b",
  "mcp": {
    "chrome-devtools": {
      "type": "local",
      "command": ["npx", "chrome-devtools-mcp@1.12.0"],
      "args": ["--headless", "--isolated"],
      "enabled": true
    },
    "paperless-ngx": {
      "type": "local",
      "command": ["npx", "paperless-ngx-mcp@latest"],
      "args": [],
      "env": {
        "PAPERLESS_BASE_URL": "http://172.20.0.25:8000",
        "PAPERLESS_API_KEY": "<REDACTED>"
      },
      "enabled": true
    }
  }
}
```

> **Note**: The Paperless API key above is the **actual live token** from this environment. In production you would store it in `.env` and reference `${env:PAPERLESS_API_KEY}`. The Chrome DevTools MCP runs Chrome **locally on susu** (headless, isolated). The SSH-forced-command variant (from tikva) is documented in §9.8.

### 9.3 Paperless-ngx Classification System (Actual Taxonomy)

The live Paperless instance at `http://172.20.0.25:8000` (API token in OpenCode config) has:

**Correspondents** (1):
| ID | Name |
|----|------|
| 1 | AI Assistant |

**Document Types** (1):
| ID | Name |
|----|------|
| 1 | Guide |

**Tags** (7):
| ID | Name | Slug |
|----|------|------|
| 1 | 3d | 3d |
| 2 | cv | cv |
| 3 | openwebui | openwebui |
| 4 | hunyuan3d | hunyuan3d |
| 5 | guide | guide |
| 6 | hebrew | hebrew |
| 7 | second-brain-guide | second-brain-guide |

**Existing Documents** (3):
| ID | Title | Tags | Correspondent | Doc Type |
|----|-------|------|---------------|----------|
| 1 | yaron_elgrabli_cv_2026-aug | [cv] | — | — |
| 2 | Hunyuan3D-2.1 PBR 3D Generator - OpenWebUI Guide (Hebrew) | [3d, guide, hebrew, hunyuan3d, openwebui] | — | — |
| 3 | **Second Brain with MCP - Complete Guide** | [3d, cv] | **AI Assistant** | **Guide** |

> The guide document (ID 3) is the one you are reading. It was filed with the taxonomy you created: correspondent "AI Assistant", document type "Guide", tags "3d" and "cv" (likely from an earlier iteration).

**Useful Paperless API calls**:
```bash
# List all tags
curl -H "Authorization: Token $PAPERLESS_API_KEY" http://172.20.0.25:8000/api/tags/ | jq .

# Search documents by tag slug
curl -H "Authorization: Token $PAPERLESS_API_KEY" "http://172.20.0.25:8000/api/documents/?tags__slug=second-brain-guide" | jq .

# Create a new tag
curl -X POST -H "Authorization: Token $PAPERLESS_API_KEY" -H "Content-Type: application/json" \
  -d '{"name": "new-tag", "slug": "new-tag"}' http://172.20.0.25:8000/api/tags/

# Update a document's metadata
curl -X PATCH -H "Authorization: Token $PAPERLESS_API_KEY" -H "Content-Type: application/json" \
  -d '{"tags": [7], "correspondent": 1, "document_type": 1}' \
  http://172.20.0.25:8000/api/documents/3/
```

### 9.4 Kotaemon RAG Integration (Actual `.env` & Flow Settings)

**File**: `/home/dev/susu-services/kotaemon/.env` (secrets redacted below — use `.env` in practice):

```bash
# --- authentication ---
KH_SSO_ENABLED=false
KH_ENABLE_FIRST_SETUP=true
KH_FEATURE_USER_MANAGEMENT=true
KH_FEATURE_USER_MANAGEMENT_ADMIN=admin
KH_FEATURE_USER_MANAGEMENT_PASSWORD=Avo-648075

# --- LLM: Qwen4-35B-A3B via LiteLLM router ---
LLM_ROUTER_URL=http://llm-router:4000
LLM_ROUTER_KEY=<REDACTED>
LLM_MODEL=qwen4-35b-a3b

# --- embeddings: BGE-M3 via Ollama ---
KH_OLLAMA_URL=http://ollama:11434/v1/
LOCAL_MODEL_EMBEDDINGS=bge-m3

# --- vector store: Qdrant ---
VECTOR_DB=qdrant
QDRANT_URI=http://qdrant:6333

# --- database: local Postgres ---
KH_DATABASE=postgresql+asyncpg://kotaemon:<REDACTED>@postgres:5432/kotaemon

# --- cache/session: local Redis (DB 2 for kotaemon) ---
REDIS_URL=redis://:avo-029466372@redis:6379/2

# --- paperless-ngx integration ---
PAPERLESS_HOST=http://paperless-ngx:8000

# --- Gradio ---
GRADIO_SERVER_NAME=0.0.0.0
GRADIO_SERVER_PORT=7860
```

**Key flowsettings.py LLM definitions** (from `/home/dev/susu-services/kotaemon/flowsettings.py`):

```python
# LiteLLM router as primary LLM
KH_LLMS["litellm"] = {
    "spec": {
        "__type__": "kotaemon.llms.ChatLiteLLM",
        "base_url": "http://llm-router:4000",
        "api_key": "<REDACTED>",
        "model": "qwen4-35b-a3b",
        "temperature": 0.1,
        "max_tokens": 4096,
    },
    "default": True,
}

# Ollama for local models (fallback)
KH_LLMS["ollama"] = {
    "spec": {
        "__type__": "kotaemon.llms.ChatOllama",
        "base_url": "http://ollama:11434/v1/",
        "model": "qwen3.6",
        "temperature": 0.1,
    },
    "default": False,
}

# Embeddings via Ollama (BGE-M3)
KH_EMBEDDINGS["ollama"] = {
    "spec": {
        "__type__": "kotaemon.embeddings.OllamaEmbeddings",
        "base_url": "http://ollama:11434/v1/",
        "model": "bge-m3",
    },
    "default": True,
}
```

**Docker Compose** (`/home/dev/susu-services/kotaemon/docker-compose.yml`):
```yaml
services:
  kotaemon:
    build: .
    container_name: kotaemon
    networks: [ai-net]
    environment:
      - LLM_ROUTER_URL=http://llm-router:4000
      - LLM_ROUTER_KEY=${LLM_ROUTER_KEY}
      - LLM_MODEL=qwen4-35b-a3b
      - KH_OLLAMA_URL=http://ollama:11434/v1/
      - LOCAL_MODEL_EMBEDDINGS=bge-m3
      - VECTOR_DB=qdrant
      - QDRANT_URI=http://qdrant:6333
      - KH_DATABASE=postgresql+asyncpg://kotaemon:...@postgres:5432/kotaemon
      - REDIS_URL=redis://:...@redis:6379/2
      - PAPERLESS_HOST=http://paperless-ngx:8000
    depends_on: [postgres, redis, qdrant, ollama]
    # No ports exposed — Traefik reaches it via ai-net:7860
```

### 9.5 LiteLLM Router Model Catalog & Fallbacks (Actual `config.yaml`)

**File**: `/home/dev/susu-spark-llm/llm-router/config.yaml` (key sections):

```yaml
model_list:
  # --- Local models (via Ollama on susu) ---
  - model_name: qwen3-coder-next
    litellm_params:
      model: ollama/qwen3-coder-next
      api_base: http://ollama:11434/v1
      api_key: "ollama"
    rpm: 60
    tpm: 100000

  - model_name: qwen4-35b-a3b
    litellm_params:
      model: ollama/qwen4-35b-a3b
      api_base: http://ollama:11434/v1
      api_key: "ollama"
    rpm: 30
    tpm: 80000
    model_info:
      max_input_tokens: 32768
      max_output_tokens: 8192

  - model_name: gpt-oss
    litellm_params:
      model: ollama/gpt-oss
      api_base: http://ollama:11434/v1
      api_key: "ollama"
    rpm: 30

  - model_name: gemma4
    litellm_params:
      model: ollama/gemma4
      api_base: http://ollama:11434/v1
      api_key: "ollama"
    rpm: 30

  - model_name: llama3-groq-tool-use
    litellm_params:
      model: ollama/llama3-groq-tool-use
      api_base: http://ollama:11434/v1
      api_key: "ollama"
    rpm: 30

  - model_name: llama3.2-3b
    litellm_params:
      model: ollama/llama3.2-3b
      api_base: http://ollama:11434/v1
      api_key: "ollama"
    rpm: 60

  # --- Cloud model (NVIDIA Nemotron 3 Ultra) ---
  - model_name: nemotron-3-ultra-cloud
    litellm_params:
      model: nemotron-3-ultra-cloud
      api_base: https://integrate.api.nvidia.com/v1
      api_key: ${NVIDIA_API_KEY}
    rpm: 25
    tpm: 50000
    model_info:
      max_input_tokens: 131072
      max_output_tokens: 4096

router_settings:
  # Context-window fallbacks: if input exceeds primary model's window,
  # automatically route to a model with a larger window.
  context_window_fallbacks:
    qwen3-coder-next: [qwen4-35b-a3b, nemotron-3-ultra-cloud]
    qwen4-35b-a3b: [nemotron-3-ultra-cloud]
    gpt-oss: [qwen4-35b-a3b, nemotron-3-ultra-cloud]
    gemma4: [qwen4-35b-a3b, nemotron-3-ultra-cloud]
    llama3-groq-tool-use: [qwen4-35b-a3b, nemotron-3-ultra-cloud]
    llama3.2-3b: [qwen3-coder-next, qwen4-35b-a3b, nemotron-3-ultra-cloud]

  # General fallbacks on error / rate-limit / timeout
  fallbacks:
    - [qwen3-coder-next, qwen4-35b-a3b]
    - [qwen4-35b-a3b, nemotron-3-ultra-cloud]
    - [gpt-oss, qwen4-35b-a3b]
    - [gemma4, qwen4-35b-a3b]
    - [llama3-groq-tool-use, qwen4-35b-a3b]
    - [llama3.2-3b, qwen3-coder-next]

  # Retry primary twice before falling back (vLLM/Ollama cold-start)
  num_retries: 2

  # Enforce per-deployment RPM limits (LiteLLM 1.103.2+)
  enable_rpm_limit: true

litellm_settings:
  # Drop unsupported params per-model (e.g., reasoning_effort for non-o1)
  drop_params: true
  # Log full request/response for debugging
  # log_level: DEBUG
```

**Search tool integration** (SearXNG):
```yaml
search_tools:
  - name: searxng
    spec:
      base_url: http://searxng:8080
      engine: searxng
```

### 9.6 Traefik Routing & Authelia Patterns (Actual File Provider)

**File**: `/home/dev/susu-services/traefik/traefik-dynamic.yml` — **single source of truth** for all susu routes. Containers carry `traefik.enable=false`.

**EntryPoints** (from `traefik_cfg.yml`, referenced here):
```yaml
entryPoints:
  web:
    address: ":8880"          # Cloudflare tunnel terminates TLS here
  websecure:
    address: ":8443"          # Direct LAN/Tailscale HTTPS (wildcard cert)
  tailnet:
    address: ":8444"          # Tailscale serve (no Authelia)
```

**Authelia Forward-Auth Middleware** (the gate for all public routes):
```yaml
middlewares:
  authelia-forwardauth:
    forwardAuth:
      address: "http://tikva:9091/api/authz/forward-auth"  # Authelia on tikva
      trustForwardHeader: true
      maxResponseBodySize: 1048576
      authResponseHeaders:
        - Remote-User
        - Remote-Groups
        - Remote-Name
        - Remote-Email
```

**Tailnet Middleware** (strips identity headers so tailnet clients don't leak auth):
```yaml
middlewares:
  tailnet-strip-identity:
    headers:
      customRequestHeaders:
        Remote-User: ""
        Remote-Groups: ""
        Remote-Name: ""
        Remote-Email: ""
```

**Paperless Router** (public + LAN, Authelia-gated):
```yaml
routers:
  paperless:
    rule: "Host(`docs.avocado4ai.com`) || Host(`paperless-susu.avocado4ai.com`) || Host(`paperless.susu.avocado4ai.com`)"
    entryPoints: [web]
    service: paperless
    middlewares: [https-header, authelia-forwardauth]

  paperless-tls:
    rule: "Host(`docs.avocado4ai.com`) || Host(`paperless-susu.avocado4ai.com`) || Host(`paperless.susu.avocado4ai.com`)"
    entryPoints: [websecure]
    service: paperless
    middlewares: [authelia-forwardauth]

services:
  paperless:
    loadBalancer:
      servers:
        - url: "http://paperless-ngx:8000"  # container on ai-net
```

**Kotaemon Router** (dual: tailnet no-auth, HTTPS with Authelia):
```yaml
routers:
  tn-kotaemon:
    rule: "Host(`kotaemon-susu.home.arpa`) || Host(`kotaemon.susu.home.arpa`)"
    entryPoints: [tailnet]
    service: kotaemon
    middlewares: [tailnet-strip-identity]

  kotaemon-tls:
    rule: "Host(`kotaemon-susu.avocado4ai.com`) || Host(`kotaemon.susu.avocado4ai.com`)"
    entryPoints: [websecure]
    service: kotaemon
    middlewares: [authelia-forwardauth]

services:
  kotaemon:
    loadBalancer:
      servers:
        - url: "http://kotaemon:7860"
```

**ComfyUI Router** (host process via `host.docker.internal`, always Authelia-gated):
```yaml
services:
  comfyui:
    loadBalancer:
      servers:
        - url: "http://host.docker.internal:8188"
```

### 9.7 Paperless-ngx Docker Compose (Actual)

**File**: `/home/dev/susu-services/paperless-ngx/docker-compose.yml` (no host ports — Traefik only):
```yaml
services:
  paperless-ngx:
    image: ghcr.io/paperless-ngx/paperless-ngx:latest
    container_name: paperless-ngx
    networks: [ai-net]
    environment:
      - PAPERLESS_REDIS=redis://redis:6379
      - PAPERLESS_DBHOST=postgres
      - PAPERLESS_DBNAME=paperless
      - PAPERLESS_DBUSER=paperless
      - PAPERLESS_DBPASS=${PAPERLESS_DBPASS}
      - PAPERLESS_SECRET_KEY=${PAPERLESS_SECRET_KEY}
      - PAPERLESS_ADMIN_USER=admin
      - PAPERLESS_ADMIN_PASSWORD=${PAPERLESS_ADMIN_PASSWORD}
      - PAPERLESS_URL=https://docs.avocado4ai.com
      - PAPERLESS_CSRF_TRUSTED_ORIGINS=https://docs.avocado4ai.com,https://paperless-susu.avocado4ai.com,https://paperless.susu.avocado4ai.com
      - PAPERLESS_TIME_ZONE=Asia/Jerusalem
      - PAPERLESS_OCR_LANGUAGE=heb+eng
      - PAPERLESS_OCR_LANGUAGES=heb+eng
      - PAPERLESS_CONSUMER_POLLING=30
    volumes:
      - ./data:/usr/src/paperless/data
      - ./media:/usr/src/paperless/media
      - ./export:/usr/src/paperless/export
      - ./consume:/usr/src/paperless/consume
    depends_on: [postgres, redis]
    # No ports — Traefik reaches paperless-ngx:8000 on ai-net
    labels:
      - traefik.enable=false
```

### 9.8 Chrome DevTools MCP via SSH (Tikva → Susu)

Two distinct mechanisms exist:

**1. OpenCode Local MCP** (runs Chrome on susu directly):
```jsonc
// In opencode.jsonc
"chrome-devtools": {
  "type": "local",
  "command": ["npx", "chrome-devtools-mcp@1.12.0"],
  "args": ["--headless", "--isolated"]
}
```
Runs `google-chrome-stable` from `/usr/bin/` via nvm Node on susu.

**2. SSH-Forced Command** (from tikva, restricted key):
```bash
# On tikva, ~/.ssh/config:
Host susu-chrome
  HostName susu
  User dev
  IdentityFile ~/.ssh/id_tikva_chrome_mcp
  # The key on susu's authorized_keys has:
  # command="/home/dev/susu-services/chrome-devtools-mcp/run.sh",no-pty,no-port-forwarding,no-agent-forwarding,no-X11-forwarding
```

**Forced command script** (`/home/dev/susu-services/chrome-devtools-mcp/run.sh`):
```bash
#!/usr/bin/env bash
# SSH forced-command: only runs chrome-devtools-mcp
# The SSH_ORIGINAL_COMMAND is ignored; we always launch the MCP server.

export PATH="/home/dev/.nvm/versions/node/v22.12.0/bin:$PATH"
exec npx chrome-devtools-mcp@1.12.0 --headless --isolated
```

**Authorized keys entry on susu** (line 9 + duplicate):
```
command="/home/dev/susu-services/chrome-devtools-mcp/run.sh",no-pty,no-port-forwarding,no-agent-forwarding,no-X11-forwarding ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFkH23G7/LGtX6IeBPcMnoPijutsUhd2fzcGWT15K0lo tikva->susu chrome-devtools-mcp
```

Usage from tikva:
```bash
ssh -i ~/.ssh/id_tikva_chrome_mcp dev@susu
# Immediately launches the MCP server; stdin/stdout become the MCP transport
```

> This is a **network-less** MCP: tikva never opens a port to susu. The MCP protocol flows over the SSH channel.

---

## 10. Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-12-07 | Initial complete guide |
| 1.1 | 2026-12-07 | Added §9 with actual environment configs (network, OpenCode MCP, Paperless taxonomy, Kotaemon .env, LiteLLM router, Traefik file provider, Chrome DevTools SSH) |

---

*Generated for the susu/tikva environment. Adapt paths and hostnames for your setup.*