"""Domain models.

Relationships
-------------
User 1 ---- * Project      (one-to-many: a user owns many projects)
Project 1 -- * Task        (one-to-many: a project has many tasks)
Task * ---- * User         (many-to-many: contributors; a user can contribute
                            to tasks in many projects and a task can have
                            many contributors)
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from .exceptions import ValidationError
from .utils import normalize

TODO = "todo"
DONE = "done"
STATUSES = (TODO, DONE)


def _new_id() -> str:
    return uuid.uuid4().hex[:8]


class Entity:
    """Base class: every entity has an id and a creation timestamp."""

    def __init__(self, entity_id: Optional[str] = None, created_at: Optional[str] = None):
        self._id = entity_id or _new_id()
        self._created_at = created_at or datetime.now().isoformat(timespec="seconds")

    @property
    def id(self) -> str:
        return self._id

    @property
    def created_at(self) -> str:
        return self._created_at

    def to_dict(self) -> dict:
        return {"id": self._id, "created_at": self._created_at}

    def __eq__(self, other: object) -> bool:
        return type(self) is type(other) and self._id == other._id  # type: ignore[attr-defined]

    def __hash__(self) -> int:
        return hash((type(self).__name__, self._id))


class User(Entity):
    def __init__(self, name: str, email: Optional[str] = None, **kwargs):
        super().__init__(**kwargs)
        self.name = name
        self.email = email
        self.projects: List[Project] = []

    def add_project(self, project: "Project") -> None:
        if project not in self.projects:
            self.projects.append(project)

    def to_dict(self) -> dict:
        data = super().to_dict()
        data.update({"name": self.name, "email": self.email})
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        return cls(
            name=data["name"],
            email=data.get("email"),
            entity_id=data["id"],
            created_at=data.get("created_at"),
        )

    def __repr__(self) -> str:
        return f"User(name={self.name!r})"


class Task(Entity):
    def __init__(
        self,
        title: str,
        due_date: Optional[str] = None,
        status: str = TODO,
        contributors: Optional[List[User]] = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        if status not in STATUSES:
            raise ValidationError(f"Invalid status '{status}'. Use one of {STATUSES}.")
        self.title = title
        self.due_date = due_date
        self.status = status
        self.contributors: List[User] = list(contributors or [])
        self.project: Optional[Project] = None  # set by Project.add_task

    @property
    def is_done(self) -> bool:
        return self.status == DONE

    def complete(self) -> None:
        self.status = DONE

    def assign(self, user: User) -> bool:
        """Add a contributor. Returns False if they were already assigned."""
        if user in self.contributors:
            return False
        self.contributors.append(user)
        return True

    def to_dict(self) -> dict:
        data = super().to_dict()
        data.update(
            {
                "title": self.title,
                "status": self.status,
                "due_date": self.due_date,
                "contributor_ids": [u.id for u in self.contributors],
            }
        )
        return data

    @classmethod
    def from_dict(cls, data: dict, users_by_id: Dict[str, User]) -> "Task":
        contributors = [
            users_by_id[uid] for uid in data.get("contributor_ids", []) if uid in users_by_id
        ]
        return cls(
            title=data["title"],
            due_date=data.get("due_date"),
            status=data.get("status", TODO),
            contributors=contributors,
            entity_id=data["id"],
            created_at=data.get("created_at"),
        )

    def __repr__(self) -> str:
        return f"Task(title={self.title!r}, status={self.status!r})"


class Project(Entity):
    def __init__(
        self,
        title: str,
        owner: User,
        description: str = "",
        due_date: Optional[str] = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.title = title
        self.owner = owner
        self.description = description
        self.due_date = due_date
        self.tasks: List[Task] = []
        owner.add_project(self)

    def add_task(self, task: Task) -> None:
        task.project = self
        self.tasks.append(task)

    def find_task(self, title: str) -> Optional[Task]:
        key = normalize(title)
        return next((t for t in self.tasks if normalize(t.title) == key), None)

    @property
    def progress(self) -> Tuple[int, int]:
        """(completed, total) task counts."""
        return sum(t.is_done for t in self.tasks), len(self.tasks)

    def to_dict(self) -> dict:
        data = super().to_dict()
        data.update(
            {
                "title": self.title,
                "description": self.description,
                "due_date": self.due_date,
                "owner_id": self.owner.id,
                "tasks": [t.to_dict() for t in self.tasks],
            }
        )
        return data

    @classmethod
    def from_dict(cls, data: dict, owner: User, users_by_id: Dict[str, User]) -> "Project":
        project = cls(
            title=data["title"],
            owner=owner,
            description=data.get("description", ""),
            due_date=data.get("due_date"),
            entity_id=data["id"],
            created_at=data.get("created_at"),
        )
        for raw_task in data.get("tasks", []):
            project.add_task(Task.from_dict(raw_task, users_by_id))
        return project

    def __repr__(self) -> str:
        return f"Project(title={self.title!r}, owner={self.owner.name!r})"
