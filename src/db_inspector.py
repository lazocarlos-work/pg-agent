import os
from pathlib import Path
import psycopg
from psycopg.rows import dict_row


class PostgresInspector:
    def __init__(self, db_url: str | None = None, schema_file: str | None = None):
        self.db_url = db_url or os.getenv("DATABASE_URL")
        self.schema_file = schema_file

        if not self.db_url and not self.schema_file:
            raise ValueError(
                "Debes proporcionar DATABASE_URL o la ruta a un archivo --schema."
            )

    def _get_connection(self):
        if not self.db_url:
            raise RuntimeError("No hay DATABASE_URL configurada para conexión en vivo.")
        return psycopg.connect(self.db_url, row_factory=dict_row)

    def get_tables_schema(self) -> str:
        """Obtiene tablas, columnas, tipos de datos y llaves foráneas del esquema public."""
        if self.schema_file and not self.db_url:
            return Path(self.schema_file).read_text(encoding="utf-8")

        query = """
        SELECT
            c.table_name,
            c.column_name,
            c.data_type,
            c.is_nullable,
            c.column_default,
            tc.constraint_type,
            ccu.table_name AS foreign_table,
            ccu.column_name AS foreign_column
        FROM information_schema.columns c
        LEFT JOIN information_schema.key_column_usage kcu
            ON c.table_name = kcu.table_name
            AND c.column_name = kcu.column_name
            AND c.table_schema = kcu.table_schema
        LEFT JOIN information_schema.table_constraints tc
            ON kcu.constraint_name = tc.constraint_name
            AND kcu.table_schema = tc.table_schema
        LEFT JOIN information_schema.constraint_column_usage ccu
            ON tc.constraint_name = ccu.constraint_name
            AND tc.table_schema = ccu.table_schema
        WHERE c.table_schema = 'public'
        ORDER BY c.table_name, c.ordinal_position;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()

        if not rows:
            return "No se encontraron tablas en el esquema 'public'."

        tables: dict[str, list[str]] = {}
        for r in rows:
            col_desc = f"  - {r['column_name']} ({r['data_type']}"
            if r["is_nullable"] == "NO":
                col_desc += ", NOT NULL"
            if r["constraint_type"] == "PRIMARY KEY":
                col_desc += ", PK"
            elif r["constraint_type"] == "FOREIGN KEY":
                col_desc += f", FK -> {r['foreign_table']}({r['foreign_column']})"
            col_desc += ")"
            tables.setdefault(r["table_name"], []).append(col_desc)

        output = []
        for table, cols in tables.items():
            output.append(f"Tabla: {table}\n" + "\n".join(cols))
        return "\n\n".join(output)

    def get_existing_routines(self) -> str:
        """Lista nombres y firmas de funciones y triggers existentes de forma compacta."""
        if self.schema_file and not self.db_url:
            return "Modo archivo estático."

        funcs_query = """
        SELECT p.proname AS name, pg_get_function_arguments(p.oid) AS args
        FROM pg_proc p
        JOIN pg_namespace n ON p.pronamespace = n.oid
        WHERE n.nspname = 'public' AND p.prokind = 'f';
        """
        triggers_query = """
        SELECT tgname AS name, tgrelid::regclass::text AS table_name
        FROM pg_trigger
        WHERE NOT tgisinternal;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(funcs_query)
            funcs = cur.fetchall()
            cur.execute(triggers_query)
            triggers = cur.fetchall()

        sections = []
        if funcs:
            sections.append("Funciones: " + ", ".join(f"{f['name']}({f['args']})" for f in funcs))
        if triggers:
            sections.append("Triggers: " + ", ".join(f"{t['name']} ON {t['table_name']}" for t in triggers))

        return " | ".join(sections) if sections else "Sin funciones ni triggers previos."

    def validate_sql_sandbox(self, sql_code: str) -> str:
        """
        Valida sintaxis y existencia de objetos ejecutando el SQL dentro de una
        transacción que siempre finaliza con ROLLBACK (cero cambios persistentes).
        """
        if not self.db_url:
            return "Validación omitida: no hay conexión activa a PostgreSQL (modo archivo .sql)."

        try:
            with self._get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("BEGIN;")
                    cur.execute(sql_code)
                    cur.execute("ROLLBACK;")
            return "VALIDACIÓN EXITOSA: El código SQL/PLpgSQL es sintácticamente válido y compatible con el esquema actual."
        except Exception as e:
            return f"ERROR DE VALIDACIÓN EN POSTGRESQL:\n{e}"
        
    def get_existing_indexes(self) -> str:
        """Lista los índices existentes en el esquema public de forma compacta."""
        if self.schema_file and not self.db_url:
            return "Modo archivo estático: revisa los CREATE INDEX en el esquema."

        query = """
        SELECT tablename, indexdef
        FROM pg_indexes
        WHERE schemaname = 'public'
        ORDER BY tablename, indexname;
        """
        with self._get_connection() as conn, conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()

        if not rows:
            return "Sin índices personalizados."

        return "\n".join(f"- {r['tablename']}: {r['indexdef']}" for r in rows)

    def explain_query(self, sql_query: str) -> str:
        """Obtiene el plan de ejecución EXPLAIN sin ejecutar ni modificar datos."""
        if not self.db_url:
            return "EXPLAIN no disponible en modo archivo estático."

        try:
            with self._get_connection() as conn, conn.cursor() as cur:
                cur.execute("BEGIN;")
                cur.execute(f"EXPLAIN (FORMAT TEXT) {sql_query.rstrip(';')};")
                plan_rows = cur.fetchall()
                cur.execute("ROLLBACK;")
            return "\n".join(row["QUERY PLAN"] for row in plan_rows)
        except Exception as e:
            return f"No se pudo obtener EXPLAIN: {e}"