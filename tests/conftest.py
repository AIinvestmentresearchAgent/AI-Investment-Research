from pathlib import Path

import pytest

from research_system.database.initialize import initialize_database


@pytest.fixture
def database_path(tmp_path: Path) -> Path:
    path = tmp_path / "test.db"
    initialize_database(path)
    return path
