# PG-Agent

A command-line tool and Visual Studio Code extension powered by **LlamaIndex** for generating, validating, and optimizing **SQL** and **PL/pgSQL** code on **PostgreSQL** databases. The system dynamically inspects relational schemas, verifies syntax in an isolated sandbox without persistence, and assists in authoring queries, stored functions, triggers (`TRIGGER`), and indexes.

## Core Capabilities

* **Metadata Introspection:** Extracts tables, columns, data types, integrity constraints (`PRIMARY KEY`, `FOREIGN KEY`), existing indexes (`pg_indexes`), and stored routines (`pg_proc`, `pg_trigger`).
* **Side-Effect-Free Transactional Validation:** Executes generated statements inside a controlled transaction (`BEGIN; ... ROLLBACK;`) to guarantee syntactic validity and schema compatibility without altering live data or database objects.
* **Execution Plan Analysis:** Evaluates `SELECT` queries via `EXPLAIN` to recommend composite indexes while avoiding duplicates of existing ones.
* **Inference Flexibility:** Supports fully local execution via **Ollama** or connection to external OpenAI-compatible providers using an API key. The same way to __db__ connection.
* **Editor Integration:** Includes a VS Code extension that validates and inserts generated SQL directly into the active editor.

## Requirements & Installation

* Python 3.11 or higher.
* `uv` package manager (recommended) or `pip`.
* **Ollama** installed locally (when using local inference) or an API key from a compatible provider.
* **PostgreSQL 17** (local installation or via Docker Compose).
* Node.js 20+ (only required if packaging the VS Code extension from source).

### Installation with `uv`

```bash
git clone <REPOSITORY_URL>
cd <PROJECT_DIRECTORY>
uv sync
```

### Installation with `pip`

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuration

Copy the environment variable template and adjust the parameters to match your setup:

```bash
cp .env.example .env
```

### Model & LLM Provider Selection

By default, the system is configured to run **`qwen2.5-coder:3b`** locally through Ollama:

```bash
ollama pull qwen2.5-coder:3b
```

This behavior can be customized in the `.env` file, via CLI flags, or in VS Code extension settings depending on hardware resources or project requirements:

1. **Alternative Local Model in Ollama:** Update `LLM_MODEL` to any model pulled in your local instance (e.g., `qwen2.5-coder:7b` or `deepseek-coder-v2`) while keeping `LLM_PROVIDER=ollama`.
2. **External OpenAI-compatible provider:** Set `LLM_PROVIDER=api` and configure `LLM_API_KEY`, `LLM_API_BASE`, and `LLM_MODEL`.

#### Configure an external provider

PG-Agent supports API-key authentication for external providers through
environment variables in `.env` (there is no separate API-key form in the VS
Code extension). For example:

```env
LLM_PROVIDER=api
LLM_API_KEY=your-provider-api-key
LLM_API_BASE=https://api.openai.com/v1
LLM_MODEL=your-provider-model
```

Set `LLM_API_BASE` and `LLM_MODEL` to the values required by your
OpenAI-compatible provider, such as OpenAI, OpenRouter, Groq, Together AI, or
Hugging Face Inference Providers. `LLM_API_BASE` defaults to
`https://api.openai.com/v1` if omitted. Keep the key private: `.env` is ignored
by Git, and requests sent to an external provider may contain the prompt and
database schema context used to generate SQL. Use Ollama with
`LLM_PROVIDER=ollama` if you want inference to stay local.

## Database Setup with Docker Compose

The repository includes a `docker-compose.yml` file to spin up a preconfigured **PostgreSQL 17** instance:

```bash
docker compose up -d
```

The corresponding connection string for `DATABASE_URL` is:

```env
DATABASE_URL=postgresql://user:hard_pass@localhost:5432/postgres
```

## VS Code Extension

The `vscode-extension/` directory contains the VS Code integration. Package and
install it locally as a `.vsix`;

```bash
cd vscode-extension
npm install
npm run package
code --install-extension pg-agent-sql-0.1.0.vsix
```

You can also install the `.vsix` through **Extensions → ... → Install from
VSIX...**. Open this repository in VS Code, configure Ollama and PostgreSQL in
`.env`, then run **PG-Agent: Generate SQL from Requirement** from the Command
Palette. Generated SQL is inserted into the active editor or opened in a new
SQL document; it is never applied to the database. See
[`vscode-extension/README.md`](vscode-extension/README.md) for settings and
prerequisites.

The extension settings `pgAgent.projectPath`, `pgAgent.pythonPath`,
`pgAgent.model`, and `pgAgent.schemaFile` can be configured under
**Settings > Extensions > PG-Agent SQL**.

## Usage Example

Automated generation and validation of a stored function and its associated trigger on the e-commerce sample schema:

```bash
uv run pg-agent ask "Create a PL/pgSQL function and a trigger on detalle_pedidos that, upon inserting an item, deducts the quantity from productos.stock_actual, records the outflow in movimientos_inventario, and raises an exception if stock is insufficient."
```