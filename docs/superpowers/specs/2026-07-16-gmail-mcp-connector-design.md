# Gmail MCP Connector — Design Spec

## Context

Build a Python MCP server (STDIO transport) that lets users connect their Gmail account via OAuth, then expose MCP tools (list_emails, search_emails, get_email, send_email) that operate on behalf of the authenticated user. Multi-user: each MCP tool call includes a `user_id`, which resolves to that user's stored OAuth tokens.

Follows naagmani v2 conventions (FastAPI, SQLAlchemy 2.0 async, Pydantic v2, proper layered architecture).

---

## Architecture

```
MCP Client (Claude Code, etc.)
    │
    │ STDIO (stdin/stdout)
    ▼
┌─────────────────────────────────────┐
│  gmail_mcp_server.py                │
│  ├── FastAPI (OAuth callbacks)       │
│  ├── MCP STDIO handler              │
│  ├── Token Broker                   │
│  └── Gmail Provider Adapter         │
└─────────────────────────────────────┘
    │
    ▼
PostgreSQL DB
  └── oauth_connections (user_id, provider, encrypted_refresh_token, token_expiry)
```

### OAuth Flow

1. **Connect request** → `POST /auth/google/start?user_id=<id>` → returns Google OAuth URL
2. **User visits URL, logs in, grants access** → Google redirects to `/auth/google/callback?code=<code>&state=<user_id>`
3. **Callback** → exchange code for tokens → encrypt and store in DB
4. **MCP tools** resolve `user_id` → load encrypted token → decrypt → refresh if needed → call Gmail API

---

## Data Model

### Table: `oauth_connections`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID | Primary key |
| `user_id` | String (indexed) | App-level user ID, passed in MCP calls |
| `provider` | String | Always "gmail" in this phase |
| `provider_account_email` | String | e.g. "alice@gmail.com" |
| `encrypted_refresh_token` | Text | AES-256 encrypted |
| `token_expiry` | DateTime | When access token expires |
| `scopes_granted` | Text | JSON string of granted scopes |
| `connected_at` | DateTime | |
| `last_used_at` | DateTime | |

### Encryption

- Refresh tokens encrypted at rest using `cryptography.Fernet` (AES-128-CBC with HMAC)
- Key stored in `config.py` as `ENCRYPTION_KEY` env var — never committed

---

## API Endpoints (FastAPI)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/auth/google/start?user_id=<id>` | Build Google OAuth URL, return it |
| `GET` | `/auth/google/callback` | Handle OAuth redirect, store tokens |
| `GET` | `/connections?user_id=<id>` | List user's connected accounts |
| `DELETE` | `/connections/<connection_id>` | Revoke token and delete connection |
| `GET` | `/healthcheck` | Liveness check |

---

## MCP Tools (STDIO)

All tools take `user_id: str` as first parameter.

| Tool | Description |
|------|-------------|
| `list_emails` | List recent emails. Params: `user_id`, `limit` (default 10), `label` (optional) |
| `search_emails` | Search by query. Params: `user_id`, `query`, `limit` (default 10) |
| `get_email` | Get single email. Params: `user_id`, `message_id` |
| `send_email` | Send email. Params: `user_id`, `to`, `subject`, `body`, `cc` (optional), `bcc` (optional) |
| `list_labels` | List Gmail labels. Params: `user_id` |
| `mark_read` | Mark email as read. Params: `user_id`, `message_id` |
| `mark_unread` | Mark email as unread. Params: `user_id`, `message_id` |

---

## Provider Abstraction Layer

Future Outlook support is planned. Interface:

```python
class BaseEmailProvider(ABC):
    @abstractmethod
    async def list_emails(self, user_id: str, limit: int, folder: str | None) -> list[EmailSchema]
    @abstractmethod
    async def search_emails(self, user_id: str, query: str, limit: int) -> list[EmailSchema]
    @abstractmethod
    async def get_email(self, user_id: str, message_id: str) -> EmailSchema
    @abstractmethod
    async def send_email(self, user_id: str, to: str, subject: str, body: str, cc: str | None, bcc: str | None) -> str
    # etc.
```

`GmailProvider(BaseEmailProvider)` implements Gmail API.
`OutlookProvider(BaseEmailProvider)` (future) implements Microsoft Graph API.

---

## Normalized Email Schema

Both providers return this schema — MCP tools and AI never see provider-specific shapes.

```python
class EmailSchema(CamelCaseModel):
    id: str
    thread_id: str
    from_address: str
    to: list[str]
    cc: list[str] | None
    subject: str
    date: datetime
    snippet: str
    body: str | None
    html_body: str | None
    is_read: bool
    labels: list[str]
    folder: str | None
    attachments: list[AttachmentSchema]
```

---

## Token Broker

Central component that:
1. Takes `(user_id, provider)` → loads encrypted refresh token from DB
2. Checks if access token is expired
3. If expired → calls Gmail refresh endpoint → stores new tokens
4. Returns valid access token (in-memory or cached)

Handles failures: if refresh fails (revoked access), raises `ConnectionNeedsReauthException`.

---

## Project Structure (naagmani layout)

```
gmail-mcp-connector/
├── pyproject.toml
├── .env.example
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── src/
│   ├── main.py
│   ├── cli.py
│   ├── config.py
│   ├── apps/
│   │   ├── __init__.py
│   │   ├── server.py
│   │   ├── handlers.py
│   │   └── oauth/
│   │       ├── controllers/
│   │       │   └── oauth.py
│   │       ├── schemas/
│   │       │   ├── request.py
│   │       │   └── response.py
│   │       ├── models/
│   │       │   └── oauth_connection.py
│   │       └── services/
│   │           └── oauth_service.py
│   ├── core/
│   │   ├── db.py
│   │   ├── exceptions.py
│   │   ├── types.py
│   │   └── utils/
│   │       ├── schema.py
│   │       ├── mixins.py
│   │       └── encryption.py
│   ├── providers/
│   │   ├── base.py
│   │   └── gmail/
│   │       ├── __init__.py
│   │       ├── client.py
│   │       └── adapter.py
│   ├── mcp/
│   │   ├── __init__.py
│   │   ├── server.py
│   │   ├── tools.py
│   │   └── token_broker.py
│   └── migrations/
│       ├── env.py
│       ├── seeder.py
│       └── versions/
└── tests/
```

---

## OAuth Scopes (Gmail)

```
https://www.googleapis.com/auth/gmail.readonly
https://www.googleapis.com/auth/gmail.send
https://www.googleapis.com/auth/gmail.modify
https://www.googleapis.com/auth/gmail.labels
```

---

## Build Order

1. `pyproject.toml` + config setup
2. Database + `oauth_connections` model + migrations
3. Encryption utilities
4. Google OAuth flow (start → callback → token storage)
5. Token broker (load + refresh)
6. Gmail provider adapter (list, search, get, send)
7. MCP STDIO server + tools
8. Connection management endpoints (list, delete)
9. Docker compose for local dev (Postgres + app)
10. Testing

---

## Verification

- Full OAuth flow tested end-to-end (connect Gmail, get redirected, tokens stored)
- MCP tool calls return normalized email data for connected user
- Multi-user isolation: user A's tokens never used for user B
- Token refresh: simulate expired token, verify refresh cycle works
- Disconnect: revoke Google token + delete from DB
