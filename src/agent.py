import os
import re
from llama_index.core.llms import LLM
from llama_index.llms.ollama import Ollama
from llama_index.llms.openai_like import OpenAILike

from src.db_inspector import PostgresInspector


def _build_llm(
    model_name: str | None = None,
    provider: str | None = None,
    api_key: str | None = None,
    api_base: str | None = None,
    base_url: str | None = None,
) -> LLM:
    resolved_provider = (provider or os.getenv("LLM_PROVIDER", "ollama")).strip().lower()
    resolved_model = (
        model_name
        or os.getenv("LLM_MODEL")
        or os.getenv("OLLAMA_MODEL")
        or "qwen2.5-coder:3b"
    )

    if resolved_provider == "ollama":
        return Ollama(
            model=resolved_model,
            base_url=base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            request_timeout=300.0,
            temperature=0.1,
            context_window=3072,
            additional_kwargs={"num_predict": 700},
        )

    resolved_key = api_key or os.getenv("LLM_API_KEY")
    if not resolved_key:
        raise ValueError("Se requiere definir LLM_API_KEY cuando LLM_PROVIDER es distinto de 'ollama'.")

    resolved_base = api_base or os.getenv("LLM_API_BASE", "https://api.openai.com/v1")
    return OpenAILike(
        model=resolved_model,
        api_key=resolved_key,
        api_base=resolved_base,
        is_chat_model=True,
        temperature=0.1,
        max_tokens=1024,
        timeout=120.0,
    )


def _extract_sql(response: str) -> str:
    match = re.fullmatch(r"\s*```(?:sql)?\s*(.*?)\s*```\s*", response, re.DOTALL | re.IGNORECASE)
    sql = match.group(1) if match else response
    sql = sql.strip()
    if not sql:
        raise RuntimeError("El modelo devolvió una respuesta vacía.")
    return sql


def generate_sql(
    user_prompt: str,
    db_url: str | None = None,
    schema_file: str | None = None,
    model_name: str | None = None,
) -> str:
    """Generate SQL using the selected schema and validate it when a DB is configured."""
    original_request = user_prompt.strip()
    if not original_request:
        raise ValueError("El requerimiento no puede estar vacío.")

    inspector = PostgresInspector(db_url=db_url, schema_file=schema_file)
    schema = inspector.get_tables_schema()
    routines = inspector.get_existing_routines()
    indexes = inspector.get_existing_indexes()
    llm = _build_llm(model_name=model_name)

    prompt = f"""Eres un asistente experto en PostgreSQL. Genera SQL/PLpgSQL que responda
al requerimiento. Usa exclusivamente objetos presentes en el esquema; no inventes
tablas ni columnas. No ejecutes ni describas cambios: devuelve solamente el código
SQL, sin bloques Markdown ni explicaciones.

ESQUEMA:
{schema}

FUNCIONES Y TRIGGERS EXISTENTES:
{routines}

ÍNDICES EXISTENTES:
{indexes}

REQUERIMIENTO:
{original_request}
"""

    for attempt in range(2):
        sql = _extract_sql(str(llm.complete(prompt).text))
        validation = inspector.validate_sql_sandbox(sql)
        if not inspector.db_url or validation.startswith("VALIDACIÓN EXITOSA"):
            return sql
        if attempt == 0 and validation.startswith("ERROR DE VALIDACIÓN"):
            prompt += f"""

La validación de PostgreSQL informó este error:
{validation}

Corrige el código y devuelve solamente el SQL completo.
"""
            continue
        raise RuntimeError(f"No se pudo validar el SQL generado:\n{validation}")

    raise RuntimeError("No se pudo generar SQL válido.")