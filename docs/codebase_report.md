# Gmail MCP Connector: Codebase Report

This document provides a comprehensive report of the **Gmail MCP Connector** codebase, explaining its purpose, design choices, and a detailed breakdown of what is required versus what is redundant.

---

## 1. What the Codebase Is
The **Gmail MCP Connector** is a unified Python backend built using **FastAPI** and **FastMCP**. It serves a dual purpose:
1. **Model Context Protocol (MCP) Server**: Exposes secure email tools (listing, searching, viewing, sending, replying, deleting, and modifying labels) over HTTP/SSE for compatible clients like **Claude Code**.
2. **REST API Gateway**: Exposes standard REST endpoints (under `/gmail/*` and `/auth/*`) that can be consumed by other LLM platforms, specifically as a **Custom GPT Action** in OpenAI.

It acts as a secure intermediary layer between AI assistants and the Google Gmail API, ensuring that credentials are encrypted, refreshed automatically, and tokens are stored securely.

---

## 2. Why It Exists (Core Design Goals)

* **Authentication Bridge**: Custom GPTs and local AI tools need a way to authenticate with Google. This codebase provides the OAuth flow and endpoints to easily start and callback authentication.
* **Automatic Token Lifecycle Management**: Access tokens expire every hour. The codebase features a **Token Broker** that automatically detects expired tokens, decrypts the refresh token, requests a new access token from Google, and updates the database seamlessly.
* **Security at Rest**: Storing plain-text OAuth refresh tokens is a severe security risk. The database layer encrypts refresh tokens using **Fernet symmetric encryption** before writing them to PostgreSQL.
* **AI-Friendly Response Truncation**: Standard Gmail payloads contain massive, unstructured email threads and heavy HTML styling that can easily blow past LLM context window limits and cost excessive tokens. The codebase parses, cleans, and truncates email bodies (limited to 5000 characters) and strips heavy HTML to optimize token usage.

---

## 3. What We Actually Need (Essential Components)

These components are the core engine of the application and are strictly required:

```
┌────────────────────────────────────────────────────────┐
│                      FastAPI App                       │
│                                                        │
│  ┌─────────────────┐ ┌───────────────┐ ┌────────────┐  │
│  │   FastMCP SSE   │ │  Gmail REST   │ │ OAuth REST │  │
│  │   /mcp/sse      │ │  /gmail/*     │ │ /auth/*    │  │
│  └────────┬────────┘ └───────┬───────┘ └──────┬─────┘  │
└───────────┼──────────────────┼────────────────┼────────┘
            │                  │                │
            ▼                  ▼                ▼
   ┌──────────────────────────────────────────────────┐
   │                  GmailProvider                   │
   │            (Business Logic & Parsing)            │
   └────────────────────────┬─────────────────────────┘
                            │
                            ▼
   ┌──────────────────────────────────────────────────┐
   │                   TokenBroker                    │
   │         (Decryption & Automatic Refresh)         │
   └────────────────────────┬─────────────────────────┘
                            │
                            ▼
                   ┌─────────────────┐
                   │   PostgreSQL    │
                   │  (OAuth Tables) │
                   └─────────────────┘
```

### A. The Core Auth & Storage Layers
* **`src/apps/oauth/`**: Manages the OAuth flow (`/auth/google/start`, `/auth/google/callback`). It includes the `/auth/google/token` proxy endpoint which allows Custom GPTs to securely exchange auth codes without making direct calls to Google.
* **`src/mcp_connector/token_broker.py`**: The background worker that checks if the database token is expired, handles token refreshes, and updates the encrypted credentials.
* **`src/core/utils/encryption.py`**: Cryptographic utility that uses the `ENCRYPTION_KEY` from `.env` to protect Google Refresh tokens.

### B. The Integration Layer
* **`src/providers/gmail/client.py`**: A clean, low-level wrapper around the raw Google Gmail API. It constructs requests to `https://gmail.googleapis.com/v1` and serializes `MIMEMultipart` messages for sending/replying.
* **`src/providers/gmail/adapter.py`**: Maps the raw Google API JSON responses to clear, unified Pydantic schemas (`EmailSchema` and `AttachmentSchema`). This is also where payload size optimization (stripping HTML, body truncation to 5000 characters) occurs.

### C. The API & Tool Interfaces
* **`src/mcp_connector/app.py` & `tools.py`**: Configures the FastMCP server and maps python functions to MCP tools.
* **`src/apps/gmail/controllers.py`**: Maps the provider adapter functions to standard REST endpoints (`GET /gmail/emails`, `POST /gmail/emails/send`, etc.) for ChatGPT Custom Actions.
* **`generate_openapi.py`**: Automates generation of `docs/openapi_chatgpt_schema.yaml`, which ChatGPT requires to map its capabilities.

---

## 4. Removed Unnecessary & Redundant Components

The following components and configuration properties were identified as redundant/deprecated and have been successfully removed:

1. **Redis Integration**:
   * Removed `REDIS_URL` from `.env`, `.env.example`, and `src/config.py` as Redis is not utilized by the application.
2. **Custom JWT Configurations**:
   * Removed `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXP`, and `REFRESH_TOKEN_EXP` from `.env`, `.env.example`, and `src/config.py`. Authentication relies directly on Google's OAuth tokens.
3. **STDIO MCP Command (`run_mcp`)**:
   * Removed the `mcp` command from `src/cli.py` (`python main.py mcp`). The unified server (`python main.py run`) handles both REST and HTTP/SSE.
4. **Scaffolding Command (`startapp`)**:
   * Removed the development scaffolding utility from `src/cli.py`.

