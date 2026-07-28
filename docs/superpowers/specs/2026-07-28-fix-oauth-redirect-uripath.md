# Fix OAuth Redirect URI Propagation Bug

## Context

The Custom GPT OAuth flow is a 2-step process:
1. User enters email → Custom OAuth Service verifies against the allowlist DB
2. User selects Gmail or Outlook → Google/Microsoft OAuth starts → user is redirected back to ChatGPT

**The bug:** After completing Google or Microsoft OAuth, the user is redirected to the `chatgpt.com` homepage instead of their specific Custom GPT page.

**Root cause:** The original ChatGPT redirect URI (e.g., `https://chat.openai.com/aip/g-d21ef432ac7de34f78babc0ea8943c4283741aea/oauth/callback`) is lost during the provider selection step. The `get_provider_select_page` function at [auth_templates.py:321-331](src/core/ui/auth_templates.py#L321-L331) uses the **custom callback URL** (`https://unwise-submucronated-nathan.ngrok-free.dev/auth/custom/callback`) as the redirect target in the provider links instead of the original ChatGPT redirect URI.

This bug affects **both** Google (Gmail) and Microsoft (Outlook) OAuth flows, since both provider options are rendered by the same `get_provider_select_page` function. Fixing this single function fixes both flows simultaneously.

## Design

### Files to Modify

1. **[src/apps/oauth/controllers/custom_oauth_server.py](src/apps/oauth/controllers/custom_oauth_server.py)** - `oauth_authorize_post` handler
2. **[src/core/ui/auth_templates.py](src/core/ui/auth_templates.py)** - `get_provider_select_page` function

### Changes

#### 1. `oauth_authorize_post` in [custom_oauth_server.py:42-80](src/apps/oauth/controllers/custom_oauth_server.py#L42-L80)

After verifying the email is allowed (line 58), decode the `state` parameter to extract the original ChatGPT redirect URI:

```python
# Add at top of file alongside other imports:
# import base64
# import json

# ...

# Decode the original state to extract ChatGPT params (inside oauth_authorize_post)
original_params = None
if state:
    try:
        original_params = json.loads(base64.urlsafe_b64decode((state + "==").encode()).decode())
    except Exception:
        pass

chatgpt_redirect_uri = (
    original_params.get("redirect_uri")  # ChatGPT's original redirect URI
    if original_params and original_params.get("redirect_uri")
    else redirect_uri  # fallback: custom callback URL
)
chatgpt_redirect_uri = chatgpt_redirect_uri.replace("chat.openai.com", "chatgpt.com")
```

Then pass `chatgpt_redirect_uri` to `get_provider_select_page`:

```python
return get_provider_select_page(
    email=email,
    custom_token=custom_token,
    original_state=state,
    redirect_uri=redirect_uri,  # still pass the custom callback URL
    chatgpt_redirect_uri=chatgpt_redirect_uri,  # NEW: the ChatGPT URI
    client_id=client_id,
    response_type=response_type,
    scope=scope,
)
```

#### 2. `get_provider_select_page` in [auth_templates.py:303-640](src/core/ui/auth_templates.py#L303-L640)

Add a new parameter `chatgpt_redirect_uri` with a fallback:

```python
def get_provider_select_page(
    email: str,
    custom_token: str,
    original_state: str,
    redirect_uri: str,
    client_id: str,
    response_type: str,
    scope: str | None = None,
    chatgpt_redirect_uri: str | None = None,
) -> str:
```

In `make_provider_link`, use `chatgpt_redirect_uri` instead of `redirect_uri`:

```python
def make_provider_link(provider: str) -> str:
    orig_params = {
        "provider": provider,
        "response_type": response_type,
        "client_id": client_id,
        "redirect_uri": chatgpt_redirect_uri or redirect_uri,  # Use ChatGPT URI if available
        "state": original_state,
        "scope": scope,
    }
    encoded_state = base64.urlsafe_b64encode(json.dumps(orig_params).encode()).decode()
    return f"/auth/custom/callback?code={custom_token}&state={encoded_state}"
```

### Data Flow After Fix (applies to both Google and Microsoft)

1. ChatGPT sends `redirect_uri=<ChatGPT-URI>` → our `start_{google|microsoft}_oauth`
2. Our server encodes `original_params` (including ChatGPT `redirect_uri`) into `state` for Custom OAuth Service
3. Custom OAuth Service's `oauth_authorize_post` decodes `state`, extracts ChatGPT `redirect_uri`
4. Passes `chatgpt_redirect_uri=<ChatGPT-URI>` to `get_provider_select_page`
5. `get_provider_select_page` uses ChatGPT URI in **both** provider links (Google + Microsoft)
6. User clicks provider → `/auth/custom/callback?code=...&state=<encoded-with-ChatGPT-URI>`
7. `custom_callback` decodes state, gets `redirect_uri=<ChatGPT-URI>` (correct!)
8. `start_{google|microsoft}_oauth` forward flow stores `chatgpt_redirect_uri=<ChatGPT-URI>`
9. After OAuth completes, the respective `_{google|microsoft}_callback` redirects to `<ChatGPT-URI>?code=...&state=...`
10. ChatGPT processes the code and redirects to the Custom GPT page ✓

### Backwards Compatibility

The `chatgpt_redirect_uri` parameter in `get_provider_select_page` defaults to `None`. If not provided (e.g., if someone calls this function without the new param), it falls back to the original `redirect_uri` (custom callback URL), preserving existing behavior.

### Edge Cases

- If `state` cannot be decoded (malformed or tampered), the function falls back to using the `redirect_uri` form field (custom callback URL). This preserves the existing error-handling behavior.
- The normalize logic (`chat.openai.com` → `chatgpt.com`) is applied in three places after the fix: (1) `oauth_authorize_post` (new), (2) `custom_callback` line 505, (3) `google_callback`/`microsoft_callback` lines 182/646. Since the operation is idempotent (once the URI uses `chatgpt.com`, subsequent replaces are no-ops), this is belt-and-suspenders and harmless.
- Need to add `import json` and `import base64` to [custom_oauth_server.py](src/apps/oauth/controllers/custom_oauth_server.py) since they are not imported at the top of the file.

## Verification

1. Run the app locally: `cd CustomGPT && uv run python main.py`
2. Simulate ChatGPT initiating the OAuth flow by calling:
   - Google: `/auth/google/start?response_type=code&client_id=...&redirect_uri=<your-ChatGPT-callback-URL>&state=<your-state>`
   - Microsoft: `/auth/microsoft/start?response_type=code&client_id=...&redirect_uri=<your-ChatGPT-callback-URL>&state=<your-state>`
3. Enter an allowed email address
4. For Google flow: Select "Google Gmail" → complete Google OAuth → verify redirect goes to **ChatGPT OAuth callback URL** (not our server)
5. For Microsoft flow: Select "Microsoft Outlook" → complete Microsoft OAuth → verify redirect goes to **ChatGPT OAuth callback URL** (not our server)
6. Verify that ChatGPT processes the code and the user ends up on the Custom GPT's chat page in both cases
