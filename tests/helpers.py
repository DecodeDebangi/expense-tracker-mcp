import os
from pathlib import Path


def assert_private(path: Path) -> None:
    """Only the owner can read the file. Windows has no Unix permissions, so it's skipped there."""
    if os.name != "nt":
        assert oct(path.stat().st_mode)[-3:] == "600"
