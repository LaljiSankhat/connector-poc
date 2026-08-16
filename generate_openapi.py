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

def transform_to_openapi_31(schema_obj):
    schema = copy.deepcopy(schema_obj)
    schema["openapi"] = "3.1.0"
    
    def walk(obj):
        if isinstance(obj, dict):
            # Convert OpenAPI 3.1 anyOf with null -> OpenAPI 3.0 nullable
            if "anyOf" in obj and isinstance(obj["anyOf"], list) and len(obj["anyOf"]) == 2:
                null_item = [x for x in obj["anyOf"] if isinstance(x, dict) and x.get("type") == "null"]
                other_item = [x for x in obj["anyOf"] if isinstance(x, dict) and x.get("type") != "null"]
                if null_item and other_item:
                    main = copy.deepcopy(other_item[0])
                    obj.update(main)
                    obj["nullable"] = True
                    del obj["anyOf"]
            for k, v in list(obj.items()):
                walk(v)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)

    walk(schema)
    return schema


def prune_unused_schemas(schema_obj):
    schema_str = json.dumps(schema_obj.get("paths", {}))
    components = schema_obj.get("components", {})
    schemas = components.get("schemas", {})
    
    referenced = set()
    changed = True
    while changed:
        changed = False
        for name, defn in schemas.items():
            if name not in referenced:
                ref_target = f"#/components/schemas/{name}"
                if ref_target in schema_str or any(ref_target in json.dumps(schemas[r]) for r in referenced):
                    referenced.add(name)
                    changed = True
                    
    components["schemas"] = {k: v for k, v in schemas.items() if k in referenced}
    return schema_obj


# Filter routes for ChatGPT schemas: includes /gmail, /outlook, and user auth routes (/auth/me, /auth/logout)
def filter_paths(schema_obj, allowed_prefixes, allowed_paths=None):
    if allowed_paths is None:
        allowed_paths = ["/auth/me", "/auth/logout"]
    schema_copy = copy.deepcopy(schema_obj)
    filtered = {}
    for path, methods in schema_obj.get("paths", {}).items():
        if any(path.startswith(prefix) for prefix in allowed_prefixes) or path in allowed_paths:
            methods_copy = copy.deepcopy(methods)
            for verb, op in methods_copy.items():
                if isinstance(op, dict) and "parameters" in op:
                    op["parameters"] = [
                        p for p in op["parameters"]
                        if not (isinstance(p, dict) and p.get("in") == "header" and p.get("name", "").lower() == "authorization")
                    ]
            filtered[path] = methods_copy
    schema_copy["paths"] = filtered
    schema_copy = prune_unused_schemas(schema_copy)
    return schema_copy


# Prepare base 3.1 schema
raw_schema_31 = transform_to_openapi_31(raw_schema)

# ---------------------------------------------------------------------------
# 1. Generate Gmail Schema
# ---------------------------------------------------------------------------
gmail_schema = filter_paths(raw_schema_31, ["/gmail"])
gmail_schema["tags"] = [
    {"name": "Gmail", "description": "Gmail email operations"},
    {"name": "OAuth", "description": "User account and session operations"}
]
gmail_schema["servers"] = [{"url": server_url, "description": "Base URL"}]
gmail_schema["components"]["securitySchemes"] = {
    "bearerAuth": {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
        "description": "Provide the Custom OAuth access token directly as Bearer token",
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
outlook_schema = filter_paths(raw_schema_31, ["/outlook"])
outlook_schema["tags"] = [
    {"name": "Outlook", "description": "Outlook email operations"},
    {"name": "OAuth", "description": "User account and session operations"}
]
outlook_schema["servers"] = [{"url": server_url, "description": "Base URL"}]
outlook_schema["components"]["securitySchemes"] = {
    "bearerAuth": {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
        "description": "Provide the Custom OAuth access token directly as Bearer token",
    }
}
outlook_schema["security"] = [{"bearerAuth": []}]

with open(docs_dir / "openapi_chatgpt_outlook_schema.json", "w") as f:
    json.dump(outlook_schema, f, indent=2)
with open(docs_dir / "openapi_chatgpt_outlook_schema.yaml", "w") as f:
    yaml.dump(outlook_schema, f, sort_keys=False)
print("Generated Outlook schemas (openapi_chatgpt_outlook_schema.json / yaml)")


# ---------------------------------------------------------------------------
# 3. Generate Combined Schema (Gmail + Outlook + Auth)
# ---------------------------------------------------------------------------
combined_schema = filter_paths(raw_schema_31, ["/gmail", "/outlook"])
combined_schema["tags"] = [
    {"name": "Gmail", "description": "Gmail email operations"},
    {"name": "Outlook", "description": "Outlook email operations"},
    {"name": "OAuth", "description": "User account and session operations"}
]
combined_schema["servers"] = [{"url": server_url, "description": "Base URL"}]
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


