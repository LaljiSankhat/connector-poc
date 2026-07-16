# Gmail MCP Connector

An MCP (Model Context Protocol) server that lets AI assistants like Claude Code connect to users' Gmail accounts via OAuth, exposing email tools (list, search, read, send) that always operate on behalf of the authenticated user.

Single server process — OAuth callbacks + MCP tools on the same port.

## Architecture

```
Browser / Claude Code
    │
    ├── HTTP (port 8080)
    │   ├── GET  /auth/google/start
    │   ├── GET  /auth/google/callback
    │   ├── GET  /connections
    │   ├── DEL  /connections/<id>
    │   ├── GET  /mcp/...          ← MCP HTTP+SSE
    │   └── GET  /healthcheck
    │
    ▼
FastAPI + FastMCP (single uvicorn process)
    ├── OAuth Controllers
    ├── Token Broker
    ├── Gmail Provider Adapter
    └── FastMCP HTTP+SSE
         │
         ▼
    PostgreSQL (tokens encrypted at rest)
```

## Quick Start

### 1. Configure Google OAuth App

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project → **APIs & Services → Credentials → OAuth Client ID**
3. Application type: **Web application**
4. Add authorized redirect URI: `http://localhost:8080/auth/google/callback`
5. Copy **Client ID** and **Client Secret**

### 2. Setup Environment

```bash
cp .env.example .env
# Fill in .env with your Google OAuth credentials and a Fernet encryption key
```

Generate an encryption key:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 3. Run with Docker

```bash
docker compose up
```

### 4. Connect a User's Gmail

```bash
# Get the OAuth URL for a user
curl "http://localhost:8080/auth/google/start?user_id=user123"
# Returns: { "data": { "auth_url": "https://accounts.google.com/..." } }

# Visit the auth_url in a browser, log in, grant access
# Google redirects to /auth/google/callback → tokens stored encrypted in PostgreSQL
```

### 5. Use MCP Tools in Claude Code

Configure in Claude Code's `~/.claude/settings.json`:

```json
{
  "mcpServers": {
    "gmail": {
      "url": "http://localhost:8080/mcp",
      "transport": "streamable-http"
    }
  }
}
```

Restart Claude Code. Available tools: `list_emails`, `search_emails`, `get_email`, `send_email`, `mark_read`, `mark_unread`, `list_labels`.

## CLI Commands

```bash
cd src

python main.py run --host 0.0.0.0 --port 8080   # Start unified server (OAuth + MCP)
python main.py make-migrations -m "add users"     # Generate migration
python main.py migrate                             # Apply migrations
python main.py rollback                            # Roll back last migration
python main.py startapp <name>                    # Scaffold new app module
```

## API Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/auth/google/start?user_id=<id>` | Get Google OAuth URL |
| `GET` | `/auth/google/callback` | OAuth callback (Google redirects here) |
| `GET` | `/connections?user_id=<id>` | List user's connected accounts |
| `DELETE` | `/connections/<id>` | Revoke and delete connection |
| `GET` | `/healthcheck` | Liveness check |
| `*` | `/mcp/*` | MCP HTTP+SSE endpoint |

## OAuth Scopes

```
https://www.googleapis.com/auth/gmail.readonly
https://www.googleapis.com/auth/gmail.send
https://www.googleapis.com/auth/gmail.modify
https://www.googleapis.com/auth/gmail.labels
```

## Project Structure

```
src/
├── apps/oauth/          # OAuth domain (controllers, models, schemas, services)
├── core/               # Shared: db, exceptions, utils
├── mcp/                # FastMCP server + token broker + tools
│   ├── server.py       # FastMCP app (mount_path="/mcp")
│   └── token_broker.py
├── providers/          # Provider abstraction (Gmail adapter)
│   └── gmail/
└── migrations/          # Alembic migrations
```
