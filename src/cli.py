from __future__ import annotations

import subprocess
from pathlib import Path

import typer
from rich.console import Console
from rich.progress import Progress

console = Console()
app = typer.Typer(add_completion=False)


@app.command()
def run(
    host: str = typer.Option("0.0.0.0", help="Host to bind to"),
    port: int = typer.Option(8080, help="Port to bind to"),
    reload: bool = typer.Option(False, help="Enable auto-reload"),
) -> None:
    import uvicorn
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
    """Run the MCP STDIO server."""
    import asyncio
    from src.mcp.server import main as mcp_main
    asyncio.run(mcp_main())


@app.command()
def make_migrations(message: str = typer.Option(..., "-m", help="Migration message")) -> None:
    console.print(f"[yellow]Generating migration: {message}[/yellow]")
    subprocess.run(
        ["alembic", "revision", "--autogenerate", "-m", message],
        cwd=Path(__file__).parent.parent,
        check=True,
    )
    console.print("[green]Migration generated successfully[/green]")


@app.command()
def migrate() -> None:
    console.print("[yellow]Applying migrations...[/yellow]")
    subprocess.run(
        ["alembic", "upgrade", "head"],
        cwd=Path(__file__).parent.parent,
        check=True,
    )
    console.print("[green]Migrations applied successfully[/green]")


@app.command()
def rollback() -> None:
    console.print("[yellow]Rolling back last migration...[/yellow]")
    subprocess.run(
        ["alembic", "downgrade", "-1"],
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
