"""Terminal rendering with rich. All user text is escaped to avoid markup injection."""
from typing import Iterable

from rich.console import Console
from rich.markup import escape
from rich.table import Table

from .models import Project, Task, User
from .utils import format_date

console = Console()
err_console = Console(stderr=True)


def success(message: str) -> None:
    console.print(f"[green]Done:[/green] {escape(message)}")


def info(message: str) -> None:
    console.print(escape(message))


def error(message: str) -> None:
    err_console.print(f"[bold red]Error:[/bold red] {escape(message)}")


def show_users(users: Iterable[User]) -> None:
    users = list(users)
    if not users:
        info("No users yet. Add one with: add-user --name NAME")
        return
    table = Table(title="Users")
    for col in ("ID", "Name", "Email", "Projects"):
        table.add_column(col)
    for u in users:
        table.add_row(u.id, escape(u.name), escape(u.email or "-"), str(len(u.projects)))
    console.print(table)


def show_projects(projects: Iterable[Project], title: str = "Projects") -> None:
    projects = list(projects)
    if not projects:
        info("No projects found.")
        return
    table = Table(title=title)
    for col in ("ID", "Title", "Owner", "Due", "Progress", "Description"):
        table.add_column(col)
    for p in projects:
        done, total = p.progress
        table.add_row(
            p.id,
            escape(p.title),
            escape(p.owner.name),
            format_date(p.due_date),
            f"{done}/{total}",
            escape(p.description or "-"),
        )
    console.print(table)


def show_tasks(tasks: Iterable[Task], title: str = "Tasks") -> None:
    tasks = list(tasks)
    if not tasks:
        info("No tasks found.")
        return
    table = Table(title=title)
    for col in ("ID", "Project", "Task", "Status", "Due", "Contributors"):
        table.add_column(col)
    for t in tasks:
        status = "[green]done[/green]" if t.is_done else "[yellow]todo[/yellow]"
        names = ", ".join(u.name for u in t.contributors) or "-"
        table.add_row(
            t.id,
            escape(t.project.title if t.project else "-"),
            escape(t.title),
            status,
            format_date(t.due_date),
            escape(names),
        )
    console.print(table)
