import pytest

from project_tracker.exceptions import ValidationError
from project_tracker.models import DONE, Project, Task, User


def test_user_project_task_relationships():
    alex = User("Alex")
    project = Project("CLI Tool", owner=alex)
    task = Task("Write parser")
    project.add_task(task)

    assert project in alex.projects
    assert task in project.tasks
    assert task.project is project


def test_progress_counts_completed_tasks():
    project = Project("P", owner=User("A"))
    t1, t2 = Task("one"), Task("two")
    project.add_task(t1)
    project.add_task(t2)
    t1.complete()
    assert t1.status == DONE
    assert project.progress == (1, 2)


def test_assign_is_idempotent():
    task, user = Task("t"), User("Sam")
    assert task.assign(user) is True
    assert task.assign(user) is False
    assert task.contributors == [user]


def test_invalid_status_rejected():
    with pytest.raises(ValidationError):
        Task("bad", status="weird")


def test_round_trip_serialization():
    alex, sam = User("Alex", "a@x.com"), User("Sam")
    project = Project("P", owner=alex, description="d", due_date="2026-01-01")
    task = Task("t", due_date="2026-02-02")
    task.assign(sam)
    project.add_task(task)

    users = {u.id: u for u in (alex, sam)}
    clone = Project.from_dict(project.to_dict(), alex, users)

    assert clone.title == "P" and clone.due_date == "2026-01-01"
    assert clone.tasks[0].contributors == [sam]
    assert clone.id == project.id
