# Master Guide: Setting Up Outlook (Microsoft 365) OAuth & Custom GPT Action

This guide walks you through setting up **Microsoft Azure App Registration** and adding **Outlook support** as a second Action in your Custom GPT.

---

## Phase 1: Azure Portal App Registration

### Step 1.1: Register a New Application
1. Go to the [Azure Portal](https://portal.azure.com/).
2. In the search bar at the top, search for **App registrations** and select it.
3. Click **+ New registration**.
4. Set the **Name** (e.g. `Outlook Custom GPT Connector`).
5. Under **Supported account types**, select:
   * **Accounts in any organizational directory (Any Microsoft Entra ID directory - Multitenant) and personal Microsoft accounts (e.g. Skype, Xbox)**.
6. Under **Redirect URI**:
   * Platform: **Web**
   * URI: `https://oauth.webhook.actions.schema.org/`
7. Click **Register**.

### Step 1.2: Obtain Client ID & Tenant ID
1. On the app **Overview** page, copy the **Application (client) ID**.
2. Note that for personal + work accounts, the **Tenant ID** is `common`.

### Step 1.3: Create Client Secret
1. In the left menu, go to **Certificates & secrets**.
2. Under **Client secrets**, click **+ New client secret**.
3. Add a description (e.g., `ChatGPT Action Secret`) and set an expiration duration.
4. Click **Add**.
5. **CRITICAL**: Copy the secret **Value** immediately (this will only be shown once).

### Step 1.4: Add Microsoft Graph API Permissions
1. In the left menu, go to **API permissions**.
2. Click **+ Add a permission** -> select **Microsoft Graph**.
3. Choose **Delegated permissions**.
4. Search for and check the following permissions:
   * `Mail.Read`
   * `Mail.ReadWrite`
   * `Mail.Send`
   * `User.Read`
   * `offline_access` (Required for refresh tokens)
5. Click **Add permissions**.

### Step 1.5: Configure Authorized Redirect URIs
1. In the left menu, go to **Authentication**.
2. Under **Web** -> **Redirect URIs**, ensure you have added:
   * `https://oauth.webhook.actions.schema.org/`
   * `https://oauth.webhook.actions.schema.org`
   * `https://chat.openai.com/aip/<your-custom-gpt-id>/oauth/callback`
   * `https://<your-ngrok-url>/auth/microsoft/callback`
3. Click **Save** at the bottom.

---

## Phase 2: Environment Setup (`.env`)

Add your Azure credentials to your `.env` file:

```env
# Microsoft OAuth (Outlook)
MICROSOFT_CLIENT_ID=<your-azure-application-client-id>
MICROSOFT_CLIENT_SECRET=<your-azure-client-secret-value>
MICROSOFT_TENANT_ID=common
MICROSOFT_REDIRECT_URI=https://chat.openai.com/aip/<your-custom-gpt-id>/oauth/callback
```

---

## Phase 3: Add Outlook Action to Custom GPT

To support both Gmail and Outlook in the **same Custom GPT**:

1. Open ChatGPT -> Edit your Custom GPT -> **Configure** tab.
2. Under **Actions**, click **Create new action** (this creates Action 2 alongside your existing Gmail Action).
3. Import the Outlook schema:
   * Either click **Import from URL** and paste `https://<your-ngrok-url>/docs/openapi_chatgpt_outlook_schema.json`
   * Or paste the raw contents of `docs/openapi_chatgpt_outlook_schema.yaml`.
4. Under **Authentication**, select **OAuth** and configure:

| Field | Value |
| :--- | :--- |
| **Client ID** | *(Your Azure Application Client ID)* |
| **Client Secret** | *(Your Azure Client Secret Value)* |
| **Authorization URL** | `https://<your-ngrok-url>/auth/microsoft/start` |
| **Token URL** | `https://<your-ngrok-url>/auth/microsoft/token` |
| **Scope** | `https://graph.microsoft.com/Mail.Read https://graph.microsoft.com/Mail.ReadWrite https://graph.microsoft.com/Mail.Send offline_access User.Read` |
| **Token Exchange Method** | Select **Default (POST request)** |

5. Click **Save** and test by asking your Custom GPT: *"List my Outlook emails"*.
