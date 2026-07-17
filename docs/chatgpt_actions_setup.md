# ChatGPT Actions Integration Setup Guide

Follow these steps to configure your Custom GPT in ChatGPT to connect with your running local MCP server (exposed via ngrok).

---

## 1. Prerequisites
- **Public URL**: You must have a running ngrok tunnel pointing to port `8081` (e.g. `https://unwise-submucronated-nathan.ngrok-free.dev`).
- **Google Cloud Project**: You must have a project in the Google Cloud Console with the **Gmail API** enabled, and configured OAuth Consent Screen.

---

## 2. Configure Google Cloud Console Credentials
In your Google Cloud Console → APIs & Services → Credentials:
1. Under **Authorized JavaScript origins**, add:
   - `https://chat.openai.com`
2. Under **Authorized redirect URIs**, add ChatGPT's callback URL:
   - `https://chat.openai.com/aip/g-65634bd86582fa493ec49bc46d4c814f22984e79/oauth/callback`
   *(Replace the `g-65634bd86582fa493ec49bc46d4c814f22984e79` with your actual Custom GPT ID once you create it in ChatGPT).*

---

## 3. Create Custom GPT in ChatGPT
1. Go to ChatGPT → **Explore GPTs** → **Create**.
2. Go to the **Configure** tab.
3. Scroll down and click **Create new action**.

---

## 4. Set Up the Action Schema
In the **Schema** input box, paste the contents of the generated schema file:
- File location: `docs/openapi_chatgpt_schema.yaml`

---

## 5. Configure OAuth Authentication in ChatGPT Action
Under **Authentication** (next to Schema), select **OAuth** and configure it with the following:

| Field | Value |
|---|---|
| **Client ID** | *(Your Google OAuth Client ID)* |
| **Client Secret** | *(Your Google OAuth Client Secret)* |
| **Authorization URL** | `https://<your-ngrok-url>/auth/google/start` |
| **Token URL** | `https://<your-ngrok-url>/auth/google/token` |
| **Scope** | `openid email profile https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/gmail.send https://www.googleapis.com/auth/gmail.modify https://www.googleapis.com/auth/gmail.labels` |
| **Token Exchange Method** | Select `Default (POST request)` or `POST body` |

---

## 6. Test the Connection
1. In the ChatGPT GPT builder preview panel on the right, send a message like *"Show me my recent emails"*.
2. ChatGPT will show a **"Sign in with [your app name]"** button.
3. Click it → Google's account picker will open.
4. Select your account, approve permissions.
5. You will see the **"Gmail Connected Successfully!"** success page.
6. Return to ChatGPT, and the GPT will proceed to fetch and list your recent emails!
