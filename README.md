# PG-Agent

A command-line tool and Visual Studio Code extension powered by **LlamaIndex** for generating, validating, and optimizing **SQL** and **PL/pgSQL** code on **PostgreSQL** databases. The system dynamically inspects relational schemas, verifies syntax in an isolated sandbox without persistence, and assists in authoring queries, stored functions, triggers (`TRIGGER`), and indexes.

## Core Capabilities

* **Metadata Introspection:** Extracts tables, columns, data types, integrity constraints (`PRIMARY KEY`, `FOREIGN KEY`), existing indexes (`pg_indexes`), and stored routines (`pg_proc`, `pg_trigger`).
* **Side-Effect-Free Transactional Validation:** Executes generated statements inside a controlled transaction (`BEGIN; ... ROLLBACK;`) to guarantee syntactic validity and schema compatibility without altering live data or database objects.
* **Iterative Self-Correction:** Captures diagnostic errors returned by the PostgreSQL engine and automatically refines the generated code.
* **Execution Plan Analysis:** Evaluates `SELECT` queries via `EXPLAIN` to recommend composite indexes while avoiding duplicates of existing ones.
* **Inference Flexibility:** Supports fully local execution via **Ollama** or connection to external OpenAI-compatible providers using an API key.
* **Live Connection & Static DDL Modes:** Operates against an active PostgreSQL instance as well as standalone schema definition files (`.sql`).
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
2. **External Provider via API Key:** Set `LLM_PROVIDER=api` and configure `LLM_API_KEY`, `LLM_API_BASE`, and `LLM_MODEL` (compatible with OpenAI, OpenRouter, Groq, Together AI, or Hugging Face Inference Providers).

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

The `vscode-extension/` directory contains the Visual Studio Code integration, which can be packaged and installed locally as a `.vsix` file (or distributed via GitHub Releases).

### Build and Install `.vsix`

```bash
cd vscode-extension
npm install
npx vsce package
code --install-extension pg-agent-sql-0.1.0.vsix
```

### Available Commands

Open the Command Palette (`Ctrl+Shift+P` / `Cmd+Shift+P`) to run:

* **`PG-Agent: Generate SQL, Function or Trigger`**: Prompts for a natural language requirement, validates the generated SQL against PostgreSQL, and inserts it into the active editor.
* **`PG-Agent: Recommend Indexes for Selected Query`**: Analyzes the currently selected `SELECT` statement using `EXPLAIN` and existing index metadata to propose composite indexes.

Extension parameters (`pg-agent.databaseUrl`, `pg-agent.llmProvider`, `pg-agent.llmModel`, `pg-agent.apiKey`, and `pg-agent.schemaFile`) can be configured directly under **Settings > Extensions > PG-Agent**.

## Usage Example

Automated generation and validation of a stored function and its associated trigger on the e-commerce sample schema:

```bash
uv run pg-agent ask "Create a PL/pgSQL function and a trigger on detalle_pedidos that, upon inserting an item, deducts the quantity from productos.stock_actual, records the outflow in movimientos_inventario, and raises an exception if stock is insufficient."
```