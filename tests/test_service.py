import pytest

from project_tracker.exceptions import NotFoundError, StorageError, ValidationError
from project_tracker.service import TrackerService
from project_tracker.storage import JsonStorage


def test_add_user_and_duplicate(service):
    service.add_user("Alex")
    with pytest.raises(ValidationError):
        service.add_user("  alex ")


def test_empty_user_name_rejected(service):
    with pytest.raises(ValidationError):
        service.add_user("   ")


def test_add_project_requires_existing_user(service):
    with pytest.raises(NotFoundError):
        service.add_project("Ghost", "Proj")


def test_projects_per_user_and_search(service):
    service.add_user("Alex")
    service.add_user("Sam")
    service.add_project("Alex", "CLI Tool", "command line app")
    service.add_project("Alex", "Website")
    service.add_project("Sam", "Mobile CLI")

    assert [p.title for p in service.list_projects("alex")] == ["CLI Tool", "Website"]
    assert {p.title for p in service.search_projects("cli")} == {"CLI Tool", "Mobile CLI"}
    assert [p.title for p in service.search_projects("cli", "Sam")] == ["Mobile CLI"]
    assert [p.title for p in service.search_projects("command")] == ["CLI Tool"]


def test_duplicate_project_title_rejected(service):
    service.add_user("Alex")
    service.add_project("Alex", "P")
    with pytest.raises(ValidationError):
        service.add_project("Alex", "p")


def test_invalid_due_date_rejected(service):
    service.add_user("Alex")
    with pytest.raises(ValidationError):
        service.add_project("Alex", "P", due="not a date")


def test_task_lifecycle_and_many_to_many(service):
    service.add_user("Alex")
    service.add_user("Sam")
    service.add_project("Alex", "P1")
    service.add_project("Alex", "P2")
    service.add_task("P1", "t1", assignees=["Sam"])
    service.add_task("P2", "t2", assignees=["Sam", "Alex"])
    service.add_task("P2", "t3")

    assert {t.title for t in service.list_tasks(user_name="Sam")} == {"t1", "t2"}
    assert service.assign_task("P2", "t3", "Sam") is True
    assert service.assign_task("P2", "t3", "Sam") is False

    service.complete_task("P1", "t1")
    assert [t.title for t in service.list_tasks(status="done")] == ["t1"]
    assert service.get_project("P1").progress == (1, 1)


def test_add_task_with_unknown_assignee_does_not_create_task(service):
    service.add_user("Alex")
    service.add_project("Alex", "P")
    with pytest.raises(NotFoundError):
        service.add_task("P", "t", assignees=["Nobody"])
    assert service.get_project("P").tasks == []


def test_edit_project_and_task(service):
    service.add_user("Alex")
    service.add_project("Alex", "Old")
    service.add_task("Old", "t")
    service.edit_project("Old", new_title="New", description="desc", due="2026-05-01")
    service.edit_task("New", "t", new_title="t2", due="2026-06-01")

    project = service.get_project("New")
    assert project.description == "desc" and project.due_date == "2026-05-01"
    assert project.tasks[0].title == "t2" and project.tasks[0].due_date == "2026-06-01"


def test_data_persists_across_instances(service, data_file):
    service.add_user("Alex")
    service.add_user("Sam")
    service.add_project("Alex", "P", due="2026-01-15")
    service.add_task("P", "t", assignees=["Sam"])
    service.complete_task("P", "t")

    reloaded = TrackerService(JsonStorage(data_file))
    task = reloaded.get_task("P", "t")
    assert task.is_done
    assert [u.name for u in task.contributors] == ["Sam"]
    assert reloaded.get_user("Alex").projects[0].title == "P"


def test_malformed_data_raises_storage_error(data_file):
    data_file.write_text('{"users": [{"id": "1"}], "projects": []}')  # user missing name
    with pytest.raises(StorageError):
        TrackerService(JsonStorage(data_file))
