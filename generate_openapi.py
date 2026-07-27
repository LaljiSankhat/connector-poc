import copy
import json
import yaml
from pathlib import Path

# Setup path so we can import src
import sys
project_root = Path(__file__).parent.resolve()
sys.path.append(str(project_root))
sys.path.append(str(project_root / "src"))

from src.apps.server import get_app
from src.config import settings

app = get_app()
raw_schema = app.openapi()

docs_dir = Path(__file__).parent / "docs"
docs_dir.mkdir(exist_ok=True)

server_url = settings.PUBLIC_URL if settings.PUBLIC_URL else "http://localhost:8081"

# ---------------------------------------------------------------------------
# 1. Generate Gmail Schema
# ---------------------------------------------------------------------------
gmail_schema = copy.deepcopy(raw_schema)
gmail_schema["paths"] = {
    path: methods for path, methods in raw_schema.get("paths", {}).items() if path.startswith("/gmail")
}
gmail_schema["tags"] = [tag for tag in raw_schema.get("tags", []) if tag.get("name") == "Gmail"]
gmail_schema["servers"] = [{"url": server_url, "description": "Base URL"}]
gmail_schema["components"] = gmail_schema.get("components", {})
gmail_schema["components"]["securitySchemes"] = {
    "bearerAuth": {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
        "description": "Provide the Google OAuth access token directly as Bearer token",
    }
}
gmail_schema["security"] = [{"bearerAuth": []}]

with open(docs_dir / "openapi_chatgpt_schema.json", "w") as f:
    json.dump(gmail_schema, f, indent=2)
with open(docs_dir / "openapi_chatgpt_schema.yaml", "w") as f:
    yaml.dump(gmail_schema, f, sort_keys=False)
print("Generated Gmail schemas (openapi_chatgpt_schema.json / yaml)")

# ---------------------------------------------------------------------------
# 2. Generate Outlook Schema
# ---------------------------------------------------------------------------
outlook_schema = copy.deepcopy(raw_schema)
outlook_schema["paths"] = {
    path: methods for path, methods in raw_schema.get("paths", {}).items() if path.startswith("/outlook")
}
outlook_schema["tags"] = [tag for tag in raw_schema.get("tags", []) if tag.get("name") == "Outlook"]
outlook_schema["servers"] = [{"url": server_url, "description": "Base URL"}]
outlook_schema["components"] = outlook_schema.get("components", {})
outlook_schema["components"]["securitySchemes"] = {
    "bearerAuth": {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
        "description": "Provide the Microsoft OAuth access token directly as Bearer token",
    }
}
outlook_schema["security"] = [{"bearerAuth": []}]

with open(docs_dir / "openapi_chatgpt_outlook_schema.json", "w") as f:
    json.dump(outlook_schema, f, indent=2)
with open(docs_dir / "openapi_chatgpt_outlook_schema.yaml", "w") as f:
    yaml.dump(outlook_schema, f, sort_keys=False)
print("Generated Outlook schemas (openapi_chatgpt_outlook_schema.json / yaml)")

# ---------------------------------------------------------------------------
# 3. Generate Unified (Gmail + Outlook) Schema
# ---------------------------------------------------------------------------
unified_schema = copy.deepcopy(raw_schema)
unified_schema["paths"] = {
    path: methods for path, methods in raw_schema.get("paths", {}).items()
    if path.startswith("/gmail") or path.startswith("/outlook") or path == "/auth/login-url"
}
unified_schema["tags"] = [tag for tag in raw_schema.get("tags", []) if tag.get("name") in ["Gmail", "Outlook", "OAuth"]]
unified_schema["servers"] = [{"url": server_url, "description": "Base URL"}]
unified_schema["security"] = []

with open(docs_dir / "openapi_chatgpt_unified_schema.json", "w") as f:
    json.dump(unified_schema, f, indent=2)
with open(docs_dir / "openapi_chatgpt_unified_schema.yaml", "w") as f:
    yaml.dump(unified_schema, f, sort_keys=False)
print("Generated Unified schemas (openapi_chatgpt_unified_schema.json / yaml)")

