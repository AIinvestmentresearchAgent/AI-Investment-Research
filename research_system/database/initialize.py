"""Initialize the research database without removing existing records."""

from pathlib import Path

from research_system.config import DATABASE_PATH
from research_system.database.connection import connect
from research_system.database.schema import SCHEMA, SCHEMA_VERSION
from research_system.database.migrations import migrate_to_v2, migrate_to_v3, migrate_to_v4, migrate_to_v5, migrate_to_v6
from research_system.validation.preservation import create_verified_backup, verify_backup


def initialize_database(path: Path = DATABASE_PATH, verified_backup: Path | None = None) -> None:
    path = Path(path)
    if path.exists() and path.stat().st_size:
        import sqlite3
        with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as probe:
            old_version = probe.execute("PRAGMA user_version").fetchone()[0]
        if 0 < old_version < SCHEMA_VERSION:
            if verified_backup is None:
                verified_backup = create_verified_backup(path)
            else:
                verify_backup(path, verified_backup)
    with connect(path) as connection:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0, 1, 2, 3, 4, 5, SCHEMA_VERSION):
            raise RuntimeError(f"Unsupported database version {version}")
        if version == 0:
            connection.executescript(SCHEMA)
            connection.execute("PRAGMA user_version = 1")
            version = 1
        if version == 1:
            migrate_to_v2(connection)
            version = 2
        if version == 2:
            # Each migration has its own transaction.
            connection.commit()
            migrate_to_v3(connection)
            version = 3
        if version == 3:
            connection.commit()
            migrate_to_v4(connection)
            version = 4
        if version == 4:
            connection.commit()
            migrate_to_v5(connection)
            version = 5
        if version == 5:
            connection.commit()
            migrate_to_v6(connection)


if __name__ == "__main__":
    initialize_database()
    print(f"Database ready at {DATABASE_PATH}")
