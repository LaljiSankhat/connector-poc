# Plan: Remove MCP Layer from CustomGPT
**Date:** 2026-07-28

## Context

The project has two communication layers:
- **REST API** (`/gmail/*`, `/outlook/*`) — used by OpenAI Custom GPT Actions
- **MCP Server** (`src/mcp_connector/app.py`) — exposed via FastMCP protocol, wraps the same Gmail/Outlook APIs

The MCP tools (`list_emails`, `search_emails`, `send_email`, etc.) are thin wrappers around the same provider adapters (`src/providers/gmail/adapter.py`, `src/providers/outlook/adapter.py`) that the REST API uses. Removing the MCP layer does not change any behavior for Custom GPT — it just removes unnecessary protocol translation.

## Goal

Strip the MCP layer entirely, keeping only the REST API + provider adapters + OAuth. The `TokenBroker` (currently inside `mcp_connector/`) gets moved to `core/` since it's used by both provider adapters as a shared utility.

## Scope of Change

### Files to DELETE (entire directory)

| File | Reason |
|------|--------|
| `src/mcp_connector/__init__.py` | MCP package root |
| `src/mcp_connector/app.py` | FastMCP tool definitions (redundant wrappers) |
| `src/mcp_connector/tools.py` | Gmail tool implementations (same as REST endpoints) |
| `src/mcp_connector/outlook_tools.py` | Outlook tool implementations (same as REST endpoints) |
| `src/mcp_connector/token_broker.py` | Moved to `src/core/token_broker.py` |

### Files to MODIFY

#### 1. `src/providers/gmail/adapter.py` — move TokenBroker import

**Before:**
```python
from src.mcp_connector.token_broker import TokenBroker
```

**After:**
```python
from src.core.token_broker import TokenBroker
```

#### 2. `src/providers/outlook/adapter.py` — move TokenBroker import

**Before:**
```python
from src.mcp_connector.token_broker import TokenBroker
```

**After:**
```python
from src.core.token_broker import TokenBroker
```

#### 3. `src/apps/server.py` — remove all MCP references

Remove these sections:
- Line 13: `from src.mcp_connector.app import mcp`
- Lines 24-31: `lifespan` function (MCP session manager init)
- Line 27: `_ = mcp.streamable_http_app()`
- Lines 30-31: `async with mcp.session_manager.run():`
- Line 80: `mcp_http_app = mcp.streamable_http_app()`
- Line 81: `_app.mount("/", mcp_http_app)`

Also remove the `@contextlib.asynccontextmanager` import if no other lifespan logic uses it.

#### 4. `src/config.py` — clean up defaults

**Line 30:** Change `APP_NAME` default:
```python
APP_NAME: str = "gmail-mcp-connector"  →  APP_NAME: str = "gmail-connector"
```

**Line 41:** Change `DATABASE_NAME` default:
```python
DATABASE_NAME: str = "gmail_mcp"  →  DATABASE_NAME: str = "gmail_connector"
```

#### 5. `pyproject.toml` — remove MCP dependency

Remove the `mcp[cli]>=1.2.0` entry from the dependencies list.

#### 6. `README.md` — rewrite for REST-only

- Change title/description from "MCP server" to "Gmail & Outlook REST API"
- Remove all MCP/Claude Code references
- Remove the Claude Code config section
- Update the architecture diagram (remove FastMCP, show just FastAPI)
- Remove the `/mcp/*` endpoint from the API table
- Update CLI commands section

### Files to MOVE

#### `src/core/token_broker.py` (from `src/mcp_connector/token_broker.py`)

Move the file verbatim — the internal imports are all within the same package (`src.mcp_connector` → `src.core`). Update the internal import:
- `from src.apps.oauth.models.oauth_connection import OAuthConnection` — unchanged (already uses full path)
- `from src.core.types import ProviderType` — unchanged
- `from src.core.utils.encryption import decrypt` — unchanged
- `from src.config import settings` — unchanged

No import changes needed inside the file itself since it only uses fully-qualified paths.

### Files to UPDATE (minor text changes)

#### `src/apps/oauth/controllers/oauth.py` — line 375

**Before:**
```python
headline="Gmail Connected Successfully!",
message=f"Your Gmail account <strong>{connection.provider_account_email}</strong> is now securely connected to the MCP Connector.",
```

**After:**
```python
headline="Gmail Connected Successfully!",
message=f"Your Gmail account <strong>{connection.provider_account_email}</strong> is now securely connected.",
```

Same for Outlook callback (line 741):
```python
message=f"Your Outlook account <strong>{connection.provider_account_email}</strong> is now securely connected."
```

### Files to UPDATE (docs — cleanup references)

| File | Change |
|------|--------|
| `docs/architecture.md` | Rewrite to remove MCP/FastMCP/SSE references |
| `docs/chatgpt_actions_setup.md` | Change "MCP server" → "REST API server" |
| `docs/codebase_report.md` | Remove MCP mentions |
| `docs/superpowers/specs/2026-07-16-gmail-mcp-connector-design.md` | Mark as deprecated / note removed |

## Dependency Impact

- **No breaking changes** to the REST API. All `/gmail/*`, `/outlook/*`, `/auth/*` endpoints work identically.
- **No new migrations needed.** The `oauth_connections` table is unchanged.
- **`pyproject.toml` dependency removed** — `mcp[cli]` package is no longer required.
- **No API schema changes** — `generate_openapi.py` still works against `src.apps.server:get_app` without any MCP mount.

## Risks / Edge Cases

1. **Existing deployed users** — If anyone already has the MCP client configured, their config will break. The README should note this is a breaking change for MCP clients.
2. **`src/core/` should not import from `apps/`** — per naagmani conventions, `core/` is infrastructure. But `token_broker.py` imports from `apps.oauth.models` (the `OAuthConnection` model). This is acceptable since it's an internal helper, not a public API — but worth noting as a slight convention deviation.
3. **OpenAPI docs** — No impact. The generated schemas already don't include MCP tools.

## Verification

1. `python -c "from src.apps.server import get_app; app = get_app(); print(list(app.routes))"` — confirms no MCP mount, all REST routes present
2. `python main.py run --port 8080` — server starts without errors
3. Test a Gmail REST endpoint: `curl http://localhost:8080/healthcheck` → `{"status": "ok"}`
4. Test OAuth flow still works (full flow: start → callback → connection listed)
5. `grep -r "mcp" src/` — should return zero results (only the package name in config defaults, which we changed)
6. `grep -r "FastMCP\|streamable_http" src/` — should return zero results
7. `uv sync` — no dependency resolution errors
