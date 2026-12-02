import unittest
from unittest.mock import Mock, patch

from src.agent import generate_sql


class GenerateSqlTests(unittest.TestCase):
    @patch("src.agent._build_llm")
    @patch("src.agent.PostgresInspector")
    def test_strips_sql_fence_without_live_database(self, inspector_type, build_llm):
        inspector = inspector_type.return_value
        inspector.db_url = None
        inspector.get_tables_schema.return_value = "Tabla: users"
        inspector.get_existing_routines.return_value = "Sin rutinas"
        inspector.get_existing_indexes.return_value = "Sin índices"
        build_llm.return_value.complete.return_value = Mock(
            text="```sql\nSELECT id FROM users;\n```"
        )

        result = generate_sql("List users", schema_file="schema.sql")

        self.assertEqual(result, "SELECT id FROM users;")
        inspector.validate_sql_sandbox.assert_called_once_with("SELECT id FROM users;")

    @patch("src.agent._build_llm")
    @patch("src.agent.PostgresInspector")
    def test_retries_once_after_database_validation_error(self, inspector_type, build_llm):
        inspector = inspector_type.return_value
        inspector.db_url = "postgresql://test"
        inspector.get_tables_schema.return_value = "Tabla: users"
        inspector.get_existing_routines.return_value = "Sin rutinas"
        inspector.get_existing_indexes.return_value = "Sin índices"
        inspector.validate_sql_sandbox.side_effect = [
            "ERROR DE VALIDACIÓN EN POSTGRESQL:\ncolumn missing",
            "VALIDACIÓN EXITOSA",
        ]
        llm = build_llm.return_value
        llm.complete.side_effect = [
            Mock(text="SELECT missing FROM users;"),
            Mock(text="SELECT id FROM users;"),
        ]

        result = generate_sql("List user ids", db_url="postgresql://test")

        self.assertEqual(result, "SELECT id FROM users;")
        self.assertEqual(llm.complete.call_count, 2)

    @patch("src.agent._build_llm")
    @patch("src.agent.PostgresInspector")
    def test_reports_database_validation_failure(self, inspector_type, build_llm):
        inspector = inspector_type.return_value
        inspector.db_url = "postgresql://test"
        inspector.get_tables_schema.return_value = "Tabla: users"
        inspector.get_existing_routines.return_value = "Sin rutinas"
        inspector.get_existing_indexes.return_value = "Sin índices"
        inspector.validate_sql_sandbox.return_value = (
            "ERROR DE VALIDACIÓN EN POSTGRESQL:\ncolumn missing"
        )
        build_llm.return_value.complete.return_value = Mock(
            text="SELECT missing FROM users;"
        )

        with self.assertRaisesRegex(RuntimeError, "No se pudo validar"):
            generate_sql("List user ids", db_url="postgresql://test")

