# Fix OAuth Redirect URI Propagation Bug

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the lost ChatGPT redirect URI in the provider selection step so that after completing Google or Microsoft OAuth, users are correctly redirected back to their Custom GPT page (not chatgpt.com homepage or our server).

**Architecture:** The ChatGPT redirect URI is passed by ChatGPT in the initial OAuth request query params, encoded into a state parameter for the Custom OAuth Service, but the provider selection page (`get_provider_select_page`) ignores it and uses the custom callback URL instead. The fix decodes the original state in `oauth_authorize_post` to extract the ChatGPT redirect URI and passes it through to `get_provider_select_page`, which uses it in the provider links. This single fix resolves the bug for both Google and Microsoft flows.

**Tech Stack:** Python, FastAPI, base64, json, Pydantic Settings

## Global Constraints

- The `chatgpt_redirect_uri` parameter in `get_provider_select_page` must default to `None` for backwards compatibility
- The normalize logic (`chat.openai.com` → `chatgpt.com`) is idempotent and applied at multiple points — no need to remove existing normalize calls
- If `state` cannot be decoded, fall back to the `redirect_uri` form field (custom callback URL)
- Both Google (Gmail) and Microsoft (Outlook) flows share the same `get_provider_select_page` function — fixing it fixes both
- Follow existing import patterns: add `import base64` and `import json` at the top of `custom_oauth_server.py`

---

### Task 1: Add missing imports to `custom_oauth_server.py`

**Files:**
- Modify: `src/apps/oauth/controllers/custom_oauth_server.py:1-12`

**Interfaces:**
- Consumes: Nothing (adds imports to an existing file)
- Produces: `json` and `base64` modules available for use in `oauth_authorize_post`

- [ ] **Step 1: Add `import json` and `import base64` to the top of the file**

Add these lines after the existing `from __future__ import annotations` line:

```python
import base64
import json
```

The current imports at the top of the file are:
```python
from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends, Form, Query, status
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.oauth.services.custom_gate_service import CustomGateService
from src.core.db import db_session
from src.core.exceptions import BadRequestError, UnauthorizedError
from src.config import settings
from src.core.ui.auth_templates import get_email_entry_page, get_provider_select_page
```

Insert `import base64` and `import json` right after `from __future__ import annotations` and before `from typing import Annotated`.

- [ ] **Step 2: Verify the file still parses correctly**

Run:
```bash
cd CustomGPT && python -c "import ast; ast.parse(open('src/apps/oauth/controllers/custom_oauth_server.py').read())"
```

Expected: No output (success). If there's an error, fix the import placement.
---

### Task 2: Decode original state and extract ChatGPT redirect URI in `oauth_authorize_post`

**Files:**
- Modify: `src/apps/oauth/controllers/custom_oauth_server.py:42-80` (the `oauth_authorize_post` function)

**Interfaces:**
- Consumes: `state` (form field, base64-encoded JSON from email entry page), `redirect_uri` (form field, custom callback URL)
- Produces: `chatgpt_redirect_uri` variable (str) passed to `get_provider_select_page`

- [ ] **Step 1: Add state decoding logic in `oauth_authorize_post`**

In `oauth_authorize_post` (around line 70, after `custom_token = gate_service.issue_token(email)` and before the `return get_provider_select_page(...)` call), add the following code:

```python
    # Decode the original state to extract the ChatGPT redirect URI
    chatgpt_redirect_uri = redirect_uri  # fallback: custom callback URL
    try:
        original_params = json.loads(base64.urlsafe_b64decode((state + "==").encode()).decode())
        extracted = original_params.get("redirect_uri")
        if extracted:
            chatgpt_redirect_uri = extracted
    except Exception:
        pass
    # Normalize legacy chat.openai.com → chatgpt.com
    chatgpt_redirect_uri = chatgpt_redirect_uri.replace("chat.openai.com", "chatgpt.com")
```

The exact insertion point is between:
```python
    custom_token = gate_service.issue_token(email)
```
and:
```python
    return get_provider_select_page(
```

- [ ] **Step 2: Update the `get_provider_select_page` call to pass `chatgpt_redirect_uri`**

Change the existing call from:
```python
    return get_provider_select_page(
        email=email,
        custom_token=custom_token,
        original_state=state,
        redirect_uri=redirect_uri,
        client_id=client_id,
        response_type=response_type,
        scope=scope,
    )
```

To:
```python
    return get_provider_select_page(
        email=email,
        custom_token=custom_token,
        original_state=state,
        redirect_uri=redirect_uri,
        chatgpt_redirect_uri=chatgpt_redirect_uri,
        client_id=client_id,
        response_type=response_type,
        scope=scope,
    )
```

- [ ] **Step 3: Verify syntax is correct**

Run:
```bash
cd CustomGPT && python -c "import ast; ast.parse(open('src/apps/oauth/controllers/custom_oauth_server.py').read())"
```

Expected: No output (success).
---

### Task 3: Add `chatgpt_redirect_uri` parameter to `get_provider_select_page` and use it in provider links

**Files:**
- Modify: `src/core/ui/auth_templates.py:303-331` (the `get_provider_select_page` function and its `make_provider_link` helper)

**Interfaces:**
- Consumes: `chatgpt_redirect_uri` (new optional parameter, str | None)
- Produces: Provider links (`gmail_link`, `outlook_link`) that use the ChatGPT redirect URI

- [ ] **Step 1: Add the new parameter to the function signature**

Change the function signature from:
```python
def get_provider_select_page(
    email: str,
    custom_token: str,
    original_state: str,
    redirect_uri: str,
    client_id: str,
    response_type: str,
    scope: str | None = None,
) -> str:
```

To:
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

- [ ] **Step 2: Update `make_provider_link` to use `chatgpt_redirect_uri`**

Change the `redirect_uri` value in `orig_params` from:
```python
    def make_provider_link(provider: str) -> str:
        orig_params = {
            "provider": provider,
            "response_type": response_type,
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "state": original_state,
            "scope": scope,
        }
```

To:
```python
    def make_provider_link(provider: str) -> str:
        orig_params = {
            "provider": provider,
            "response_type": response_type,
            "client_id": client_id,
            "redirect_uri": chatgpt_redirect_uri or redirect_uri,
            "state": original_state,
            "scope": scope,
        }
```

The key change is: `"redirect_uri": chatgpt_redirect_uri or redirect_uri` — this uses the ChatGPT URI if available, falling back to the custom callback URL if not.

- [ ] **Step 3: Verify syntax is correct**

Run:
```bash
cd CustomGPT && python -c "import ast; ast.parse(open('src/core/ui/auth_templates.py').read())"
```

Expected: No output (success).

---

### Task 4: Verify the fix end-to-end

**Files:**
- No new files created
- Test: Manual verification

**Interfaces:**
- Consumes: The changes from Tasks 1-3
- Produces: Verified that both Google and Microsoft OAuth flows correctly redirect to the ChatGPT OAuth callback URL after OAuth completion

- [ ] **Step 1: Start the app**

```bash
cd CustomGPT && uv run python main.py
```

Expected: Server starts on port 8080 (or the configured port).

- [ ] **Step 2: Test the Google OAuth flow**

Open a browser and navigate to:
```
http://localhost:8080/auth/google/start?response_type=code&client_id=test-client&redirect_uri=https%3A%2F%2Fchat.openai.com%2Faip%2Fg-test123%2Foauth%2Fcallback&state=test-state
```

Expected behavior:
1. User sees the email entry page
2. Enter an allowed email address → user sees the provider selection page
3. Click "Google Gmail" → URL should be `/auth/custom/callback?code=...&state=...`
4. Inspect the `state` parameter in the URL — decode it (base64url) and verify it contains `"redirect_uri": "https://chatgpt.com/aip/g-test123/oauth/callback"` (NOT the custom callback URL)

- [ ] **Step 3: Test the Microsoft OAuth flow**

Open a browser and navigate to:
```
http://localhost:8080/auth/microsoft/start?response_type=code&client_id=test-client&redirect_uri=https%3A%2F%2Fchat.openai.com%2Faip%2Fg-test123%2Foauth%2Fcallback&state=test-state
```

Expected behavior:
1. User sees the email entry page
2. Enter an allowed email address → user sees the provider selection page
3. Click "Microsoft Outlook" → URL should be `/auth/custom/callback?code=...&state=...`
4. Inspect the `state` parameter — verify it contains `"redirect_uri": "https://chatgpt.com/aip/g-test123/oauth/callback"` (NOT the custom callback URL)

- [ ] **Step 4: Test backwards compatibility**

Call `get_provider_select_page` directly (e.g., in a Python REPL or test) without the `chatgpt_redirect_uri` parameter:

```python
from src.core.ui.auth_templates import get_provider_select_page
html = get_provider_select_page(
    email="test@example.com",
    custom_token="test-token",
    original_state="test-state",
    redirect_uri="https://localhost:8080/auth/custom/callback",
    client_id="test-client",
    response_type="code",
    scope="email",
)
# Verify html contains a link to /auth/custom/callback with redirect_uri=https://localhost:8080/auth/custom/callback
```

Expected: The HTML contains the provider links with `redirect_uri` set to the custom callback URL (fallback behavior preserved).


---

## Self-Review

**1. Spec coverage:**
- Root cause identified: `get_provider_select_page` uses wrong `redirect_uri` → Task 3 fixes it
- Both Google and Microsoft flows affected → Task 3 fixes both (single function)
- Decode state in `oauth_authorize_post` → Task 2
- Backwards compatibility → Task 3 uses `chatgpt_redirect_uri or redirect_uri` fallback
- Edge case: state decode failure → Task 2 wraps in try/except
- Normalize logic → Task 2 applies normalize after extraction; existing normalize calls are belt-and-suspenders
- Imports → Task 1 adds `json` and `base64`

All spec requirements are covered.

**2. Placeholder scan:**
- No "TBD", "TODO", "implement later", or "fill in details" found
- All steps contain actual code or commands
- No "similar to Task N" references — each task is self-contained

**3. Type consistency:**
- `chatgpt_redirect_uri` is `str | None` in function signature (Task 3), `str` after fallback (Task 2) — consistent
- `make_provider_link` uses `chatgpt_redirect_uri or redirect_uri` — both resolve to `str` — consistent
- `oauth_authorize_post` passes `chatgpt_redirect_uri` as keyword argument — matches new parameter name — consistent

**4. Task right-sizing:**
- Task 1: Adds imports only (1-2 min) — worth a standalone task? Yes, because it's a dependency for Task 2 and can be committed independently.
- Task 2: Adds state decoding logic (5 min) — self-contained, testable
- Task 3: Modifies provider selection page (5 min) — self-contained, testable
- Task 4: End-to-end verification (10 min) — confirms the fix works
