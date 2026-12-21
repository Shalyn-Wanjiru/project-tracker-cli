"""Business logic: owns the object graph and keeps it in sync with storage."""
import logging
from typing import List, Optional

from .exceptions import NotFoundError, StorageError, ValidationError
from .models import Project, Task, User
from .storage import JsonStorage
from .utils import normalize, parse_due_date, require_text

logger = logging.getLogger(__name__)


class TrackerService:
    def __init__(self, storage: JsonStorage):
        self.storage = storage
        self.users: List[User] = []
        self.projects: List[Project] = []
        self.load()

    # ---------- persistence ----------
    def load(self) -> None:
        data = self.storage.load()
        try:
            users = [User.from_dict(u) for u in data.get("users", [])]
            by_id = {u.id: u for u in users}
            projects = []
            for raw in data.get("projects", []):
                owner = by_id.get(raw.get("owner_id"))
                if owner is None:
                    logger.warning("Skipping project %r: owner not found", raw.get("title"))
                    continue
                projects.append(Project.from_dict(raw, owner, by_id))
        except (KeyError, TypeError, AttributeError, ValidationError) as exc:
            raise StorageError(f"Data file is malformed ({exc!r}).") from exc
        self.users, self.projects = users, projects

    def save(self) -> None:
        self.storage.save(
            {
                "users": [u.to_dict() for u in self.users],
                "projects": [p.to_dict() for p in self.projects],
            }
        )

    # ---------- lookups ----------
    def get_user(self, name: str) -> User:
        key = normalize(name)
        for user in self.users:
            if normalize(user.name) == key:
                return user
        raise NotFoundError(f"User '{name}' not found.")

    def get_project(self, title: str) -> Project:
        key = normalize(title)
        for project in self.projects:
            if normalize(project.title) == key:
                return project
        raise NotFoundError(f"Project '{title}' not found.")

    def get_task(self, project_title: str, task_title: str) -> Task:
        project = self.get_project(project_title)
        task = project.find_task(task_title)
        if task is None:
            raise NotFoundError(f"Task '{task_title}' not found in project '{project.title}'.")
        return task

    # ---------- users ----------
    def add_user(self, name: str, email: Optional[str] = None) -> User:
        name = require_text(name, "User name")
        if any(normalize(u.name) == normalize(name) for u in self.users):
            raise ValidationError(f"User '{name}' already exists.")
        user = User(name=name, email=email.strip() if email else None)
        self.users.append(user)
        self.save()
        return user

    # ---------- projects ----------
    def add_project(
        self,
        user_name: str,
        title: str,
        description: str = "",
        due: Optional[str] = None,
    ) -> Project:
        owner = self.get_user(user_name)
        title = require_text(title, "Project title")
        if any(normalize(p.title) == normalize(title) for p in self.projects):
            raise ValidationError(f"Project '{title}' already exists.")
        project = Project(
            title=title,
            owner=owner,
            description=description or "",
            due_date=parse_due_date(due),
        )
        self.projects.append(project)
        self.save()
        return project

    def list_projects(self, user_name: Optional[str] = None) -> List[Project]:
        if user_name is None:
            return list(self.projects)
        return list(self.get_user(user_name).projects)

    def search_projects(self, query: str, user_name: Optional[str] = None) -> List[Project]:
        """Case-insensitive match on title or description."""
        needle = normalize(require_text(query, "Search query"))
        return [
            p
            for p in self.list_projects(user_name)
            if needle in normalize(p.title) or needle in normalize(p.description)
        ]

    def edit_project(
        self,
        project_title: str,
        new_title: Optional[str] = None,
        description: Optional[str] = None,
        due: Optional[str] = None,
    ) -> Project:
        project = self.get_project(project_title)
        if new_title is not None:
            new_title = require_text(new_title, "Project title")
            clash = any(
                p is not project and normalize(p.title) == normalize(new_title)
                for p in self.projects
            )
            if clash:
                raise ValidationError(f"Project '{new_title}' already exists.")
            project.title = new_title
        if description is not None:
            project.description = description
        if due is not None:
            project.due_date = parse_due_date(due)
        self.save()
        return project

    # ---------- tasks ----------
    def add_task(
        self,
        project_title: str,
        title: str,
        due: Optional[str] = None,
        assignees: Optional[List[str]] = None,
    ) -> Task:
        project = self.get_project(project_title)
        title = require_text(title, "Task title")
        if project.find_task(title):
            raise ValidationError(f"Task '{title}' already exists in '{project.title}'.")
        users = [self.get_user(n) for n in (assignees or [])]  # validate before mutating
        task = Task(title=title, due_date=parse_due_date(due))
        for user in users:
            task.assign(user)
        project.add_task(task)
        self.save()
        return task

    def assign_task(self, project_title: str, task_title: str, user_name: str) -> bool:
        task = self.get_task(project_title, task_title)
        user = self.get_user(user_name)
        added = task.assign(user)
        if added:
            self.save()
        return added

    def complete_task(self, project_title: str, task_title: str) -> Task:
        task = self.get_task(project_title, task_title)
        task.complete()
        self.save()
        return task

    def edit_task(
        self,
        project_title: str,
        task_title: str,
        new_title: Optional[str] = None,
        due: Optional[str] = None,
    ) -> Task:
        project = self.get_project(project_title)
        task = self.get_task(project_title, task_title)
        if new_title is not None:
            new_title = require_text(new_title, "Task title")
            other = project.find_task(new_title)
            if other is not None and other is not task:
                raise ValidationError(f"Task '{new_title}' already exists in '{project.title}'.")
            task.title = new_title
        if due is not None:
            task.due_date = parse_due_date(due)
        self.save()
        return task

    def list_tasks(
        self,
        project_title: Optional[str] = None,
        user_name: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Task]:
        projects = [self.get_project(project_title)] if project_title else self.projects
        user = self.get_user(user_name) if user_name else None
        tasks = []
        for project in projects:
            for task in project.tasks:
                if user is not None and user not in task.contributors:
                    continue
                if status is not None and task.status != status:
                    continue
                tasks.append(task)
        return tasks
