# PG-Agent SQL for VS Code

This extension invokes the PG-Agent Python CLI locally.

## Requirements

- VS Code 1.85+ (recommended)
- Python dependencies installed in the PG-Agent repository (`uv sync`)
- Ollama running locally with the configured model, or a provider configured
  in the repository's `.env`
- A PostgreSQL connection in `.env`, or a configured schema file

## Install from a local VSIX

From this directory, build the package:

```bash
npm install
npm run package
```

Install the generated `.vsix` from a terminal:

```bash
code --install-extension pg-agent-sql-0.1.0.vsix
```

Alternatively, in VS Code open **Extensions** → **...** → **Install from VSIX...**
and select the generated file. Restart or reload VS Code if prompted.

## Configure and use

Open the PG-Agent repository as your VS Code workspace, or set
`pgAgent.projectPath` to its absolute path in VS Code settings. The extension
uses the repository's `.venv` automatically; set `pgAgent.pythonPath` if your
Python executable is elsewhere. If you don't have a live database connection,
set `pgAgent.schemaFile` to a `.sql` schema file.

Run **PG-Agent: Generate SQL from Requirement** from the Command Palette. Enter
a natural-language requirement; generated SQL is inserted at the current
selection/cursor, or opened in a new SQL document if no editor is active.

The extension only inserts generated SQL: it does not apply the SQL to the
database. When `DATABASE_URL` is configured, PG-Agent checks generated SQL in a
transaction that is rolled back.
