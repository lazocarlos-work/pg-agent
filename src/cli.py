import asyncio
from pathlib import Path
import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from src.agent import ProgressEvent, create_pg_agent

app = typer.Typer(
    name="pg-agent",
    help="Agente IA local (LlamaIndex + Ollama) para generar consultas, funciones y triggers en PostgreSQL.",
    add_completion=False,
)
console = Console()


async def _run_query(
    prompt: str,
    db_url: str | None,
    schema: str | None,
    model: str | None,
) -> str:
    workflow = create_pg_agent(
        db_url=db_url,
        schema_file=schema,
        model_name=model,
    )
    handler = workflow.run(user_msg=prompt)

    async for event in handler.stream_events():
        if isinstance(event, ProgressEvent):
            console.print(f"[dim]→ {event.message}[/dim]")

    result = await handler
    return str(result)


@app.command()
def ask(
    prompt: str = typer.Argument(..., help="Requerimiento en lenguaje natural."),
    db_url: str | None = typer.Option(None, "--db-url", "-d", help="URI de conexión PostgreSQL."),
    schema: Path | None = typer.Option(None, "--schema", "-s", help="Ruta a un archivo .sql de esquema."),
    model: str | None = typer.Option(None, "--model", "-m", help="Modelo de Ollama a utilizar."),
):
    """Genera y valida una consulta SQL, función PL/pgSQL o trigger a partir de un enunciado."""
    load_dotenv()
    schema_path = str(schema) if schema else None
    console.print(Panel.fit("[bold cyan]PG-Agent (LlamaIndex + Ollama)[/bold cyan]"))

    try:
        result = asyncio.run(_run_query(prompt, db_url, schema_path, model))
        console.print("\n")
        console.print(Markdown(result))
    except Exception as e:
        detalle = str(e) or repr(e)
        console.print(f"[bold red]Error al ejecutar el agente:[/bold red] {detalle}")
        raise typer.Exit(code=1)


@app.command()
def chat(
    db_url: str | None = typer.Option(None, "--db-url", "-d", help="URI de conexión PostgreSQL."),
    schema: Path | None = typer.Option(None, "--schema", "-s", help="Ruta a un archivo .sql de esquema."),
    model: str | None = typer.Option(None, "--model", "-m", help="Modelo de Ollama a utilizar."),
):
    """Inicia una sesión interactiva en la terminal."""
    load_dotenv()
    schema_path = str(schema) if schema else None
    workflow = create_pg_agent(db_url=db_url, schema_file=schema_path, model_name=model)

    console.print(
        Panel.fit(
            "[bold green]Modo interactivo PG-Agent[/bold green]\n"
            "Escribe tu requerimiento o [bold]salir[/bold] para terminar."
        )
    )

    async def _chat_loop():
        while True:
            user_input = console.input("\n[bold yellow]Tú > [/bold yellow]").strip()
            if not user_input:
                continue
            if user_input.lower() in {"salir", "exit", "quit"}:
                break
            handler = workflow.run(user_msg=user_input)
            async for event in handler.stream_events():
                if isinstance(event, ProgressEvent):
                    console.print(f"[dim]→ {event.message}[/dim]")
            result = await handler
            console.print("\n")
            console.print(Markdown(str(result)))

    asyncio.run(_chat_loop())


if __name__ == "__main__":
    app()