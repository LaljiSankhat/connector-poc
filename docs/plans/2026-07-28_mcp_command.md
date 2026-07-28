# Plan: Add `python main.py mcp` standalone command
**Date:** 2026-07-28

## Context

Currently the MCP server is only accessible by running the full unified server via `python main.py run`, which starts both the OAuth/REST API endpoints AND the MCP HTTP+SSE endpoint together. The user wants a standalone `mcp` CLI subcommand that starts ONLY the MCP server layer — useful for debugging, development, or environments where OAuth/REST isn't needed.

## Goal

Add a new CLI subcommand `mcp` to `src/cli.py` so the user can run:

```bash
python main.py mcp --host 0.0.0.0 --port 8080
```

This will start uvicorn with the FastMCP HTTP+SSE server mounted at `/mcp`, without loading the OAuth/REST routers.

## Key Files

| File | Role |
|------|------|
| `src/cli.py` | Add the new `mcp` command (modify) |
| `src/mcp_connector/app.py` | Already has `mcp = FastMCP(...)` and `mcp.streamable_http_app()` — no changes needed |

## Implementation Steps

### Step 1: Add `mcp` command to CLI

In `src/cli.py`, after the existing `run` command, add a new Typer command:

```python
@app.command()
def mcp(
    host: str = typer.Option(settings.APP_HOST, help="Host to bind to"),
    port: int = typer.Option(settings.APP_PORT, help="Port to bind to"),
    reload: bool = typer.Option(settings.APP_DEBUG, help="Enable auto-reload"),
) -> None:
    """Start the MCP server (FastMCP HTTP+SSE) standalone, without OAuth/REST routes."""
    project_root = Path(__file__).parent.parent.resolve()
    os.chdir(project_root)
    os.environ["PYTHONPATH"] = str(project_root)

    from src.mcp_connector.app import mcp

    # Get the streamable HTTP app from FastMCP and mount it with uvicorn
    mcp_app = mcp.streamable_http_app()

    uvicorn.run(
        mcp_app,
        host=host,
        port=port,
        reload=reload,
    )
```

### Step 2: Ensure lifespan is handled

The existing `src/apps/server.py:lifespan` function initializes the MCP session manager. The standalone `mcp` command must also run this. Two approaches:
- **Option A:** Move the lifespan logic into a shared utility that both commands call.
- **Option B:** Import and call the lifespan manager directly in the `mcp` command.

Recommended: **Option A** — extract the lifespan logic into `src/mcp_connector/session_lifecycle.py` so both commands reuse it.

### Step 3: Update README

Add the new command to the CLI section in `README.md`:

```
python main.py mcp --host 0.0.0.0 --port 8080   # Start MCP-only server
```

## Verification

1. Run `python main.py mcp --port 8080` — server starts, no OAuth/REST errors.
2. Check that `/mcp/sse` responds (MCP SSE endpoint).
3. Check that `/healthcheck` does NOT exist (since REST routes aren't loaded).
4. Test a tool call via an MCP client (e.g., Claude Code config pointing to `http://localhost:8080/mcp`).
5. Verify `python main.py run` still works (full server, all routes including `/mcp/*`).
