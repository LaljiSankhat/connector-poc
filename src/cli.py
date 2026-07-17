from __future__ import annotations

import os
import subprocess
from pathlib import Path

import typer
from rich.console import Console
from rich.progress import Progress

from src.config import settings

project_root = Path(__file__).parent.parent.resolve()
os.environ["PYTHONPATH"] = str(project_root)

def get_alembic_cmd() -> str:
    venv_alembic = project_root / ".venv" / "bin" / "alembic"
    if venv_alembic.exists():
        return str(venv_alembic)
    return "alembic"

console = Console()
app = typer.Typer(add_completion=False)


@app.command()
def run(
    host: str = typer.Option(settings.APP_HOST, help="Host to bind to"),
    port: int = typer.Option(settings.APP_PORT, help="Port to bind to"),
    reload: bool = typer.Option(settings.APP_DEBUG, help="Enable auto-reload"),
) -> None:
    import os
    import uvicorn

    # Resolve project root (parent of src/)
    project_root = Path(__file__).parent.parent.resolve()
    os.chdir(project_root)
    os.environ["PYTHONPATH"] = str(project_root)

    from src.apps.server import get_app
    uvicorn.run(
        "src.apps.server:get_app",
        host=host,
        port=port,
        reload=reload,
        factory=True,
    )


@app.command(name="mcp")
def run_mcp() -> None:
    """Run the MCP STDIO server (deprecated — use `python main.py run` for HTTP+SSE)."""
    import asyncio
    from src.mcp_connector.app import mcp
    asyncio.run(mcp.run())


@app.command()
def make_migrations(message: str = typer.Option(..., "-m", help="Migration message")) -> None:
    console.print(f"[yellow]Generating migration: {message}[/yellow]")
    subprocess.run(
        [get_alembic_cmd(), "revision", "--autogenerate", "-m", message],
        cwd=Path(__file__).parent.parent,
        check=True,
    )
    console.print("[green]Migration generated successfully[/green]")


@app.command()
def migrate() -> None:
    console.print("[yellow]Applying migrations...[/yellow]")
    subprocess.run(
        [get_alembic_cmd(), "upgrade", "head"],
        cwd=Path(__file__).parent.parent,
        check=True,
    )
    console.print("[green]Migrations applied successfully[/green]")


@app.command()
def rollback() -> None:
    console.print("[yellow]Rolling back last migration...[/yellow]")
    subprocess.run(
        [get_alembic_cmd(), "downgrade", "-1"],
        cwd=Path(__file__).parent.parent,
        check=True,
    )
    console.print("[green]Rollback complete[/green]")


@app.command()
def startapp(name: str) -> None:
    console.print(f"[yellow]Scaffolding app: {name}[/yellow]")

    app_dir = Path(__file__).parent / "apps" / name
    if app_dir.exists():
        console.print(f"[red]App '{name}' already exists[/red]")
        raise typer.Exit(1)

    for subdir in ["controllers", "schemas", "models", "services"]:
        (app_dir / subdir).mkdir(parents=True)

    (app_dir / "__init__.py").touch()
    (app_dir / "controllers" / "__init__.py").touch()
    (app_dir / "schemas" / "__init__.py").touch()
    (app_dir / "models" / "__init__.py").touch()
    (app_dir / "services" / "__init__.py").touch()

    console.print(f"[green]App '{name}' scaffolded at {app_dir}[/green]")


if __name__ == "__main__":
    app()
