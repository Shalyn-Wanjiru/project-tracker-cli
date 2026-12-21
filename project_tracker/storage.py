"""JSON file persistence with defensive error handling."""
import json
import logging
import os
import tempfile
from pathlib import Path

from .exceptions import StorageError

logger = logging.getLogger(__name__)



class JsonStorage:
    def __init__(self, path):
        self.path = Path(path)

    def load(self) -> dict:
        """Read the data file. A missing or empty file means 'no data yet'."""
        if not self.path.exists():
            logger.debug("Data file %s not found; starting empty", self.path)
            return {"users": [], "projects": []}
        try:
            text = self.path.read_text(encoding="utf-8")
            if not text.strip():
                return {"users": [], "projects": []}
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise StorageError(f"Data file {self.path} is not valid JSON: {exc}") from exc
        except OSError as exc:
            raise StorageError(f"Could not read {self.path}: {exc}") from exc
        if not isinstance(data, dict):
            raise StorageError(f"Data file {self.path} has an unexpected structure.")
        return data

    def save(self, data: dict) -> None:
        """Write atomically (temp file + rename) so a crash can't corrupt data."""
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as tmp:
                    json.dump(data, tmp, indent=2)
                os.replace(tmp_name, self.path)
            except BaseException:
                if os.path.exists(tmp_name):
                    os.unlink(tmp_name)
                raise
        except OSError as exc:
            raise StorageError(f"Could not write {self.path}: {exc}") from exc
        logger.debug("Saved data to %s", self.path)
