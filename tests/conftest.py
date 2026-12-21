import pytest

from project_tracker.service import TrackerService
from project_tracker.storage import JsonStorage


@pytest.fixture
def data_file(tmp_path):
    return tmp_path / "data.json"


@pytest.fixture
def service(data_file):
    return TrackerService(JsonStorage(data_file))
