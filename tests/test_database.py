from research_system.database.connection import connect
from research_system.database.initialize import initialize_database
from research_system.database.schema import TABLES, SCHEMA_VERSION


def test_initialization_creates_tables(database_path):
    with connect(database_path) as connection:
        names = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert set(TABLES).issubset(names)
        assert connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_initialization_can_be_repeated(database_path):
    initialize_database(database_path)
    initialize_database(database_path)
