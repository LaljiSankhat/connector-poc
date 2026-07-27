# Gated Custom OAuth Integration Guide

This guide provides a comprehensive, step-by-step walkthrough to start the microservice, initialize the database, configure CustomGPT, and set up the gated OAuth actions in ChatGPT.

---

## 1. System Architecture

The custom gatekeeper architecture ensures that users must authenticate through the custom OAuth allowlist before they can connect to Google (Gmail) or Microsoft (Outlook).

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Browser
    participant ChatGPT as ChatGPT Custom Action
    participant CGPT as CustomGPT Service
    participant COAuth as CustomOAuthService (Microservice)
    participant DB as PostgreSQL (Shared Database)

    User->>ChatGPT: Clicks "Connect Gmail/Outlook"
    ChatGPT->>Browser: Redirects browser to CustomGPT /auth/google/start
    Browser->>CGPT: GET /auth/google/start (no custom token)
    CGPT-->>Browser: Redirects (307) to CustomOAuthService /oauth/authorize (with encoded state)
    Browser->>COAuth: Load Custom OAuth Login page
    
    Note over User,COAuth: Custom Authentication Loop
    User->>COAuth: Enters email and submits
    COAuth->>DB: Check if email is whitelisted & active
    DB-->>COAuth: Returns active status
    COAuth-->>Browser: Redirects (303) back to CustomGPT /auth/custom/callback?code=...&state=...
    
    Browser->>CGPT: GET /auth/custom/callback
    CGPT->>COAuth: POST /oauth/token (Exchange code)
    COAuth-->>CGPT: Returns Custom JWT Access Token
    CGPT-->>Browser: Redirects (307) to /auth/google/start?custom_token=<JWT_TOKEN> (preserving state)
    
    Browser->>CGPT: GET /auth/google/start?custom_token=<JWT_TOKEN>
    CGPT->>DB: Verifies email allowlist status from JWT claims
    DB-->>CGPT: Validated
    CGPT-->>Browser: Redirects (307) to Google Consent Page
```

---

## 2. Prerequisites & Database Setup

Both services share the same database (`gmail_mcp`) to read and write the allowlist.

1. **Start the database** (PostgreSQL container):
   ```bash
   # In the root CustomGPT directory, bring up the docker-compose postgres container
   docker compose up -d postgres
   ```
   *Note: Postgres will map host port `5433` to container port `5432`.*

2. **Run migrations** to create the custom OAuth tables:
   ```bash
   cd CustomOAuthService
   # Generate if needed
   uv run python main.py make-migrations -m "initial"
   # Apply migrations
   uv run python main.py migrate
   ```

---

## 3. Starting the Services

### Start the Custom OAuth Microservice
Run the microservice on port `8083`:
```bash
cd CustomOAuthService
uv run python main.py run --port 8083 --reload
```
- OpenID configuration: `http://localhost:8083/.well-known/openid-configuration`
- Main authorize page: `http://localhost:8083/oauth/authorize`

### Start the CustomGPT Main Service
Run the primary service on port `8082`:
```bash
cd CustomGPT
uv run python main.py run --port 8082 --reload
```
- API Docs: `http://localhost:8082/docs`

---

## 4. Admin Setup (Allowlisting Users)

Before a user can log in, an admin must add their email to the whitelist using the admin API key.

1. **Add a user** (e.g. `test@example.com`):
   ```bash
   curl -X POST http://localhost:8083/api/admin/users \
     -H "Content-Type: application/json" \
     -H "X-Admin-Key: admin123" \
     -d '{"email": "test@example.com", "displayName": "First User"}'
   ```

2. **List all allowed users**:
   ```bash
   curl -X GET http://localhost:8083/api/admin/users \
     -H "X-Admin-Key: admin123"
   ```

3. **Deactivate a user**:
   ```bash
   curl -X PATCH http://localhost:8083/api/admin/users/test@example.com \
     -H "Content-Type: application/json" \
     -H "X-Admin-Key: admin123" \
     -d '{"isActive": false}'
   ```

---

## 5. Setting up ChatGPT Custom Actions

To expose these gated endpoints to ChatGPT, follow these steps to configure your GPT Action.

### 1. Set Up Public Tunneling (e.g., ngrok)
Since ChatGPT must access your locally running services, you need to expose them.
```bash
# Tunnel CustomGPT
ngrok http 8082
# Tunnel CustomOAuthService
ngrok http 8083
```
*Take note of the generated secure public URLs (e.g. `https://<customgpt-id>.ngrok-free.dev` and `https://<oauth-id>.ngrok-free.dev`).*

Update the `.env` configuration files for both projects with these public URLs:
- `CustomGPT/.env` -> `PUBLIC_URL=https://<customgpt-id>.ngrok-free.dev`
- `CustomOAuthService/.env` -> `PUBLIC_URL=https://<oauth-id>.ngrok-free.dev`

### 2. Configure Custom GPT Authentication
In the ChatGPT Custom Action setting page:

1. Under **Authentication**, select **OAuth**.
2. Fill out the credentials fields:
   - **Client ID**: `my-app-client-id`
   - **Client Secret**: `my-app-client-secret-change-me`
   - **Authorization URL**: `https://<oauth-id>.ngrok-free.dev/oauth/authorize`
   - **Token URL**: `https://<oauth-id>.ngrok-free.dev/oauth/token`
   - **Scope**: `openid email`
3. Save the authentication settings. ChatGPT will provide you with a callback redirect URL. Register this redirect URL in your Custom OAuth Service config if needed.

### 3. Add Custom Actions OpenAPI Schema
Use the following schema, replacing `<customgpt-id>` with your CustomGPT ngrok URL. This ensures ChatGPT sends the custom OAuth token as a Bearer token in the `Authorization` header:

```yaml
openapi: 3.1.0
info:
  title: Gated CustomGPT Action API
  version: 1.0.0
  description: OAuth gated actions to access Gmail and Outlook services.
servers:
  - url: https://<customgpt-id>.ngrok-free.dev
paths:
  /auth/google/start:
    get:
      summary: Start Google OAuth Flow
      operationId: startGoogleOauth
      description: Initiates Google login after custom auth verification passes.
      security:
        - OAuth2Bearer: []
      parameters:
        - name: user_id
          in: query
          required: true
          schema:
            type: string
  /auth/microsoft/start:
    get:
      summary: Start Microsoft OAuth Flow
      operationId: startMicrosoftOauth
      description: Initiates Outlook login after custom auth verification passes.
      security:
        - OAuth2Bearer: []
      parameters:
        - name: user_id
          in: query
          required: true
          schema:
            type: string
components:
  securitySchemes:
    OAuth2Bearer:
      type: oauth2
      flows:
        authorizationCode:
          authorizationUrl: https://<oauth-id>.ngrok-free.dev/oauth/authorize
          tokenUrl: https://<oauth-id>.ngrok-free.dev/oauth/token
          scopes:
            openid: Access openid profile info
            email: Access user email
```

With this configuration:
- ChatGPT will handle the OAuth flow against `CustomOAuthService` to fetch a Bearer token.
- Once authenticated, ChatGPT will send the bearer token automatically when making calls to `/auth/google/start` or `/auth/microsoft/start`, satisfying the CustomGPT validation gate!
