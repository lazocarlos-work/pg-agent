from pathlib import Path
import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from src.agent import generate_sql

app = typer.Typer(
    name="pg-agent",
    help="Agente IA local (LlamaIndex + Ollama) para generar consultas, funciones y triggers en PostgreSQL.",
    add_completion=False,
)
console = Console()


@app.command()
def ask(
    prompt: str = typer.Argument(..., help="Requerimiento en lenguaje natural."),
    db_url: str | None = typer.Option(None, "--db-url", "-d", help="URI de conexión PostgreSQL."),
    schema: Path | None = typer.Option(None, "--schema", "-s", help="Ruta a un archivo .sql de esquema."),
    model: str | None = typer.Option(None, "--model", "-m", help="Modelo de Ollama a utilizar."),
    plain: bool = typer.Option(False, "--plain", help="Imprime solo el SQL generado, para integraciones."),
):
    """Genera y valida una consulta SQL, función PL/pgSQL o trigger a partir de un enunciado."""
    load_dotenv()
    schema_path = str(schema) if schema else None

    try:
        result = generate_sql(prompt, db_url=db_url, schema_file=schema_path, model_name=model)
        if plain:
            typer.echo(result)
        else:
            console.print(Panel.fit("[bold cyan]PG-Agent[/bold cyan]"))
            console.print("\n")
            console.print(Markdown(f"```sql\n{result}\n```"))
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

    console.print(
        Panel.fit(
            "[bold green]Modo interactivo PG-Agent[/bold green]\n"
            "Escribe tu requerimiento o [bold]salir[/bold] para terminar."
        )
    )

    while True:
        user_input = console.input("\n[bold yellow]Tú > [/bold yellow]").strip()
        if user_input.lower() in {"salir", "exit", "quit"}:
            break
        if not user_input:
            continue
        try:
            result = generate_sql(
                user_input,
                db_url=db_url,
                schema_file=schema_path,
                model_name=model,
            )
            console.print("\n")
            console.print(Markdown(f"```sql\n{result}\n```"))
        except Exception as e:
            console.print(f"[bold red]Error al ejecutar el agente:[/bold red] {e}")


if __name__ == "__main__":
    app()