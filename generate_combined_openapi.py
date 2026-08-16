import copy
import json
import yaml
from pathlib import Path
import sys

# Setup path so we can import src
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
# Generate Combined Schema (Gmail + Outlook + User Auth)
# ---------------------------------------------------------------------------
combined_schema = copy.deepcopy(raw_schema)
allowed_paths = ["/auth/me", "/auth/logout"]
filtered_paths = {}
for path, methods in raw_schema.get("paths", {}).items():
    if path.startswith("/gmail") or path.startswith("/outlook") or path in allowed_paths:
        methods_copy = copy.deepcopy(methods)
        for verb, op in methods_copy.items():
            if isinstance(op, dict) and "parameters" in op:
                op["parameters"] = [
                    p for p in op["parameters"]
                    if not (isinstance(p, dict) and p.get("in") == "header" and p.get("name", "").lower() == "authorization")
                ]
        filtered_paths[path] = methods_copy
combined_schema["paths"] = filtered_paths
combined_schema["tags"] = [
    tag for tag in raw_schema.get("tags", []) 
    if tag.get("name") in ["Gmail", "Outlook", "OAuth"]
]
combined_schema["servers"] = [{"url": server_url, "description": "Base URL"}]
combined_schema["components"] = combined_schema.get("components", {})
combined_schema["components"]["securitySchemes"] = {
    "bearerAuth": {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
        "description": "Provide the Custom OAuth access token directly as Bearer token",
    }
}
combined_schema["security"] = [{"bearerAuth": []}]

with open(docs_dir / "openapi_chatgpt_combined_schema.json", "w") as f:
    json.dump(combined_schema, f, indent=2)
with open(docs_dir / "openapi_chatgpt_combined_schema.yaml", "w") as f:
    yaml.dump(combined_schema, f, sort_keys=False)
print("Generated Combined schemas (openapi_chatgpt_combined_schema.json / yaml)")
