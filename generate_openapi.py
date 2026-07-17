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
openapi_schema = app.openapi()

# Filter paths to only include gmail routes
filtered_paths = {}
for path, methods in openapi_schema.get("paths", {}).items():
    if path.startswith("/gmail"):
        filtered_paths[path] = methods

# Update schema
openapi_schema["paths"] = filtered_paths

# Remove tags other than Gmail
openapi_schema["tags"] = [tag for tag in openapi_schema.get("tags", []) if tag.get("name") == "Gmail"]

# Set public servers
if settings.PUBLIC_URL:
    openapi_schema["servers"] = [{"url": settings.PUBLIC_URL, "description": "Public base URL"}]
else:
    openapi_schema["servers"] = [{"url": "http://localhost:8081", "description": "Local base URL"}]

# Configure security definitions
openapi_schema["components"] = openapi_schema.get("components", {})
openapi_schema["components"]["securitySchemes"] = {
    "bearerAuth": {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
        "description": "Provide the Google OAuth access token directly as Bearer token"
    }
}

# Apply security globally to all endpoints
openapi_schema["security"] = [{"bearerAuth": []}]

# Ensure output directory exists
docs_dir = Path(__file__).parent / "docs"
docs_dir.mkdir(exist_ok=True)

# Save as JSON
json_path = docs_dir / "openapi_chatgpt_schema.json"
with open(json_path, "w") as f:
    json.dump(openapi_schema, f, indent=2)
print(f"Generated {json_path}")

# Save as YAML
yaml_path = docs_dir / "openapi_chatgpt_schema.yaml"
with open(yaml_path, "w") as f:
    yaml.dump(openapi_schema, f, sort_keys=False)
print(f"Generated {yaml_path}")
