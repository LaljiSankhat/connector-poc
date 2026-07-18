# System Architecture: Gmail MCP & REST Connector

This document details the architecture, component interaction, and data flows of the **Gmail MCP Connector** system.

---

## 1. System Topology Overview

The connector acts as a secure proxy between LLM-based clients (such as OpenAI Custom GPTs or Claude Code) and Google's Gmail API.

```
                  ┌────────────────────────────────────────┐
                  │            OpenAI Custom GPT           │
                  └──────────────────┬─────────────────────┘
                                     │ (REST API via HTTPS)
                                     ▼
┌──────────────────┐       ┌──────────────────┐
│   Claude Code    ├──────>│   Ngrok Tunnel   │
└──────────────────┘       └─────────┬────────┘
  (SSE via HTTP/SSE)                 │ (Forwarded TCP Traffic)
                                     ▼
                  ┌────────────────────────────────────────┐
                  │    Uvicorn / FastAPI Web Service       │
                  │              (Port 8081)               │
                  └──────────┬──────────────────┬──────────┘
                             │                  │
                             ▼                  ▼
                    ┌────────────────┐ ┌────────────────┐
                    │ PostgreSQL DB  │ │   Google API   │
                    │ (OAuth Tokens) │ │    (Gmail)     │
                    └────────────────┘ └────────────────┘
```

* **Local Environment**: Run inside a Python virtual environment or Docker, connected to a local or containerized **PostgreSQL** database.
* **Ngrok Tunnel**: Translates local port `8081` traffic into a public SSL/TLS `https://*.ngrok-free.dev` address. This is required because both ChatGPT and Google OAuth require public, HTTPS endpoints.
* **Google API Gateway**: The final recipient of all mail requests (list, search, send, reply, modify).

---

## 2. Component Architecture

### A. FastAPI HTTP & Lifespan Server (`src/apps/server.py`)
* Coordinates routes from all applications (OAuth, Gmail REST, and FastMCP SSE).
* Mounts the FastMCP HTTP transport layer at the root (`/`) to process SSE streams.
* Handles **lifespan events** to initialize the background MCP session managers and database connection pools.

### B. OAuth Controller & Proxy (`src/apps/oauth/controllers/oauth.py`)
Provides the endpoints to orchestrate the OAuth 2.0 flow:
1. **Redirect Initiator (`/auth/google/start`)**:
   Constructs Google's Authorization URL. If ChatGPT initiates it (`response_type=code`), it preserves ChatGPT's `state` parameter and redirects the user directly to Google.
2. **Success Callback (`/auth/google/callback`)**:
   Accepts callback parameters from Google, completes the token exchange, saves the tokens to PostgreSQL (encrypted), and serves a polished success webpage to the user.
3. **Token Proxy (`/auth/google/token`)**:
   Acts as a broker. It intercepts token requests sent by ChatGPT, forwards them directly to Google OAuth endpoints, and returns the tokens to ChatGPT.

### C. Token Broker (`src/mcp_connector/token_broker.py`)
* Automatically manages token lifecycle.
* Checks if `token_expiry` has passed.
* If expired, it decrypts the refresh token using the system's `ENCRYPTION_KEY`, requests a new access token from Google, updates the PostgreSQL database, and returns the fresh token.

### D. Gmail Provider Adapter (`src/providers/gmail/`)
* **`client.py`**: Executes the HTTP calls to Google's Gmail API, using raw payloads and formatting attachments or Multi-Part MIME strings for sending.
* **`adapter.py`**: Business logic layer. It parses complex multi-part email payloads, extracts plain text bodies, truncates text to 5,000 characters (to stay within LLM context window limits), and formats them into clean Pydantic model schemas.

---

## 3. Data Flows

### Flow A: Custom GPT Actions OAuth Setup (Token Proxy)
This flow is used when configuring the Custom GPT with OAuth authentication where ChatGPT itself holds the token.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant GPT as ChatGPT Custom GPT
    participant Srv as Connector Server (FastAPI)
    participant Google as Google OAuth API

    User->>GPT: Triggers Gmail Action
    GPT->>User: Renders "Sign in with..." link
    User->>GPT: Clicks "Sign in"
    GPT->>Srv: GET /auth/google/start?response_type=code&redirect_uri=chatgpt_callback&state=xyz
    Note over Srv: Detects response_type=code<br/>Forwards ChatGPT's redirect_uri & state
    Srv->>User: Redirects (307 Temp Redirect) to Google Consent Screen
    User->>Google: Authenticates & grants access
    Google->>GPT: Redirects back to chatgpt_callback with auth_code
    GPT->>Srv: POST /auth/google/token (exchanges auth_code)
    Note over Srv: Proxy forwards request to Google
    Srv->>Google: POST https://oauth2.googleapis.com/token
    Google->>Srv: Returns Access Token & Refresh Token
    Srv->>GPT: Returns tokens to ChatGPT
    Note over GPT: Stores tokens securely in OpenAI session
```

---

### Flow B: Custom GPT Action calling Gmail REST API
Once authenticated, ChatGPT communicates directly with the `/gmail/*` REST API.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant GPT as ChatGPT Custom GPT
    participant Srv as Connector Server (FastAPI)
    participant Google as Google Gmail API

    User->>GPT: "List my recent emails"
    Note over GPT: Extracts stored Access Token
    GPT->>Srv: GET /gmail/emails (with Header: Authorization Bearer <Google_Access_Token>)
    Note over Srv: Initializes GmailProvider<br/>with direct Access Token
    Srv->>Google: GET https://gmail.googleapis.com/v1/users/me/messages
    Google->>Srv: Returns raw JSON email list
    Note over Srv: Parsed, cleaned and truncated<br/>to save LLM payload size
    Srv->>GPT: Returns clean JSON array of emails
    GPT->>User: Summarizes and displays emails
```

---

### Flow C: Claude Code (Local FastMCP SSE Client)
For local clients (like Claude Code), the credentials are stored in the local PostgreSQL database, and the client communicates over Server-Sent Events (SSE).

```mermaid
sequenceDiagram
    autonumber
    participant Claude as Claude Code (MCP Client)
    participant Srv as Connector Server (FastAPI)
    participant DB as PostgreSQL Database
    participant Google as Google API / OAuth

    Claude->>Srv: Establishes SSE connection at /mcp/sse
    Srv->>Claude: Sends connection parameters (Ready)
    Claude->>Srv: POST /mcp/message (Calls tool "list_emails" for user123)
    Srv->>DB: Query OAuth connection details for user123
    DB->>Srv: Returns Encrypted Refresh Token
    Note over Srv: TokenBroker checks expiry.<br/>If expired, refreshes with Google
    Srv->>Google: (If Expired) Refresh OAuth access token
    Google->>Srv: Returns new Access Token
    Srv->>DB: Save updated Access Token & Expiry
    Srv->>Google: GET https://gmail.googleapis.com/v1/users/me/messages (Authorized)
    Google->>Srv: Returns raw messages
    Note over Srv: Processes, cleans and wraps in MCP payload
    Srv->>Claude: Sends SSE message (Tool response)
```

---

## 4. Security & Isolation Model

1. **Encryption at Rest**:
   OAuth Refresh tokens are encrypted using **Fernet symmetric encryption** (from the `cryptography` package). The secret key is loaded from the environment (`ENCRYPTION_KEY`). Even if the PostgreSQL database is compromised, the refresh tokens remain completely unreadable without the key.
2. **Access Token Lifespan**:
   Access tokens are ephemeral and expire after 1 hour. No refresh tokens are ever exposed to the client in standard REST calls.
3. **No Local State Storage**:
   The FastAPI web service is entirely stateless. Sessions are managed either within the target database (for local/SSE clients) or by the client themselves (OpenAI Custom GPT session storage).
