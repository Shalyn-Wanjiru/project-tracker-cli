import json

import pytest

from project_tracker.exceptions import StorageError
from project_tracker.storage import JsonStorage


def test_missing_file_returns_empty(tmp_path):
    assert JsonStorage(tmp_path / "nope.json").load() == {"users": [], "projects": []}


def test_save_then_load(tmp_path):
    storage = JsonStorage(tmp_path / "sub" / "data.json")
    storage.save({"users": [{"id": "1"}], "projects": []})
    assert storage.load()["users"] == [{"id": "1"}]


def test_corrupt_json_raises(tmp_path):
    path = tmp_path / "data.json"
    path.write_text("{not json")
    with pytest.raises(StorageError):
        JsonStorage(path).load()


def test_non_object_json_raises(tmp_path):
    path = tmp_path / "data.json"
    path.write_text(json.dumps([1, 2, 3]))
    with pytest.raises(StorageError):
        JsonStorage(path).load()


def test_empty_file_is_ok(tmp_path):
    path = tmp_path / "data.json"
    path.write_text("")
    assert JsonStorage(path).load() == {"users": [], "projects": []}
