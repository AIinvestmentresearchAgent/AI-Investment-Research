"""Open SQLite connections with relationship checking enabled."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from research_system.config import DATABASE_PATH


@contextmanager
def connect(path: Path = DATABASE_PATH) -> Iterator[sqlite3.Connection]:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        with connection:
            yield connection
    finally:
        connection.close()
