# Custom GPT Unified Action & Custom OAuth Gate Setup Guide

This guide explains how to configure a single, unified **ChatGPT Custom GPT Action** with our custom OAuth security gate to support both **Google Gmail** and **Microsoft Outlook** integrations.

---

## 1. System Architecture Overview

With the Custom OAuth Gate, ChatGPT connects through a single authentication entrypoint instead of managing separate actions.

```
┌─────────────────────────────────────────────────────────┐
│                    ChatGPT Custom GPT                   │
└────────────────────────────┬────────────────────────────┘
                             │
                             ▼ (Click "Log in / Connect")
┌─────────────────────────────────────────────────────────┐
│ Step 1: Custom OAuth Gate (/auth/custom/start)          │
│ ➔ Prompts user for System Admin Key                     │
└────────────────────────────┬────────────────────────────┘
                             │ (Admin Key Validated)
                             ▼
┌─────────────────────────────────────────────────────────┐
│ Step 2: Provider Selection (/auth/custom/select)        │
│ ➔ User selects [Google Gmail] or [Microsoft Outlook]    │
└────────────────────────────┬────────────────────────────┘
                             │ (Provider Chosen)
                             ▼
┌─────────────────────────────────────────────────────────┐
│ Step 3: Provider OAuth (Google / Microsoft)             │
│ ➔ User consents email permissions                       │
└────────────────────────────┬────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────┐
│ Redirect back to ChatGPT (Callback URL)                 │
└─────────────────────────────────────────────────────────┘
```

---

## 2. Environment Configuration

Ensure your `.env` file includes the Custom OAuth settings:

```env
# Custom OAuth Security Gate
CUSTOM_OAUTH_ADMIN_KEY=your-secret-admin-key-here
CUSTOM_OAUTH_SESSION_TTL_SECONDS=600

# Google OAuth Credentials
GOOGLE_CLIENT_ID=your-google-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-google-client-secret
GOOGLE_REDIRECT_URI=http://localhost:8080/auth/google/callback

# Microsoft OAuth Credentials (Outlook)
MICROSOFT_CLIENT_ID=your-microsoft-client-id
MICROSOFT_CLIENT_SECRET=your-microsoft-client-secret
MICROSOFT_TENANT_ID=common
MICROSOFT_REDIRECT_URI=http://localhost:8080/auth/microsoft/callback
```

---

## 3. Generate Unified OpenAPI Schema

To generate the combined OpenAPI specification containing all Gmail and Outlook endpoints:

```bash
uv run python generate_openapi.py
```

This will produce the unified schema file:
- `docs/openapi_chatgpt_unified_schema.json`
- `docs/openapi_chatgpt_unified_schema.yaml`

---

## 4. ChatGPT Action Center Configuration

1. Log into ChatGPT and navigate to **My GPTs** → **Edit GPT** → **Configure** tab.
2. Click **Add Action**.
3. Copy the entire contents of `docs/openapi_chatgpt_unified_schema.json` and paste it into the **Schema** text box.
4. Click the **Authentication** gear icon next to Actions and select **None**.
   *(No OAuth settings, Client IDs, or Token URLs are needed in ChatGPT Action settings because authentication and token storage are handled directly by our server and database).*

---

## 5. How Users Authenticate

1. User asks Custom GPT to read or send email (e.g. *"Check my unread emails"* or *"Start login"*).
2. If the user hasn't authenticated yet or asks to log in, ChatGPT calls `get_login_url` or gets a 401 response containing the login link:
   ```
   https://<YOUR_SERVER_DOMAIN>/auth/custom/start?user_id=default_user
   ```
3. ChatGPT presents a clickable markdown link in the chat.
4. User opens the link in their browser:
   - Enters system **Admin Key** (e.g. `admin123`).
   - Chooses **Google Gmail** or **Microsoft Outlook**.
   - Consents to email permissions on Google or Microsoft.
5. Tokens are saved securely in your PostgreSQL database.
6. The user returns to ChatGPT, and all email actions work immediately!

### Recommended Custom GPT Instructions (System Prompt)

Add this directive to your Custom GPT **Instructions** field:

```markdown
If an email action returns an authentication error (401), or if the user asks to log in, sign in, or connect their email account, call the `get_login_url` action and provide the resulting link to the user as a clear clickable markdown link, e.g.:
"[Click here to Connect Your Email Account](https://<YOUR_DOMAIN>/auth/custom/start?user_id=default_user)"
```

---

## 6. Testing the Custom OAuth Flow

1. Open your Custom GPT and type a request like *"List my latest emails"*.
2. Click **"Log in with <Your App>"**.
3. A pop-up window loads `https://<YOUR_SERVER_DOMAIN>/auth/custom/start`.
4. Enter your system **Admin Key** (e.g. `admin123`).
5. On successful verification, choose between **Google Gmail** and **Microsoft Outlook**.
6. Complete the provider consent screen.
7. Upon redirect back to ChatGPT, all email tools (Gmail & Outlook) will be authenticated and operational!
