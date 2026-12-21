"""Command-line interface (argparse subcommands)."""
import argparse
import os
from pathlib import Path

from . import ui
from .exceptions import TrackerError
from .models import STATUSES
from .service import TrackerService
from .storage import JsonStorage
from .utils import setup_logging

DEFAULT_DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "data.json"


# ---------- command handlers ----------
def cmd_add_user(service: TrackerService, args) -> None:
    user = service.add_user(args.name, args.email)
    ui.success(f"Added user '{user.name}' (id {user.id}).")


def cmd_list_users(service: TrackerService, args) -> None:
    ui.show_users(service.users)


def cmd_add_project(service: TrackerService, args) -> None:
    project = service.add_project(args.user, args.title, args.description, args.due)
    ui.success(f"Added project '{project.title}' for {project.owner.name}.")


def cmd_list_projects(service: TrackerService, args) -> None:
    projects = service.list_projects(args.user)
    ui.show_projects(projects, title=f"Projects for {args.user}" if args.user else "Projects")


def cmd_search_projects(service: TrackerService, args) -> None:
    ui.show_projects(
        service.search_projects(args.query, args.user), title=f"Search: {args.query}"
    )


def cmd_edit_project(service: TrackerService, args) -> None:
    if args.new_title is None and args.description is None and args.due is None:
        raise TrackerError("Nothing to change. Use --new-title, --description or --due.")
    project = service.edit_project(args.project, args.new_title, args.description, args.due)
    ui.success(f"Updated project '{project.title}'.")


def cmd_add_task(service: TrackerService, args) -> None:
    task = service.add_task(args.project, args.title, args.due, args.assign)
    ui.success(f"Added task '{task.title}' to '{args.project}'.")


def cmd_list_tasks(service: TrackerService, args) -> None:
    ui.show_tasks(service.list_tasks(args.project, args.user, args.status))


def cmd_assign_task(service: TrackerService, args) -> None:
    if service.assign_task(args.project, args.task, args.user):
        ui.success(f"Assigned {args.user} to '{args.task}'.")
    else:
        ui.info(f"{args.user} is already assigned to '{args.task}'.")


def cmd_complete_task(service: TrackerService, args) -> None:
    task = service.complete_task(args.project, args.task)
    ui.success(f"Marked '{task.title}' as complete.")


def cmd_edit_task(service: TrackerService, args) -> None:
    if args.new_title is None and args.due is None:
        raise TrackerError("Nothing to change. Use --new-title or --due.")
    task = service.edit_task(args.project, args.task, args.new_title, args.due)
    ui.success(f"Updated task '{task.title}'.")


# ---------- parser ----------
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="project-tracker",
        description="Manage users, projects and tasks from the command line.",
    )
    parser.add_argument(
        "--data",
        default=os.environ.get("PM_DATA_FILE", str(DEFAULT_DATA_FILE)),
        help="path to the JSON data file (env: PM_DATA_FILE)",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="show debug logs")
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    def add(name, func, help_text):
        p = sub.add_parser(name, help=help_text, description=help_text)
        p.set_defaults(func=func)
        return p

    p = add("add-user", cmd_add_user, "Create a user")
    p.add_argument("--name", required=True)
    p.add_argument("--email")

    add("list-users", cmd_list_users, "List all users")

    p = add("add-project", cmd_add_project, "Add a project to a user")
    p.add_argument("--user", required=True, help="owner's name")
    p.add_argument("--title", required=True)
    p.add_argument("--description", default="")
    p.add_argument("--due", help="due date, e.g. 2026-03-01")

    p = add("list-projects", cmd_list_projects, "List projects (optionally for one user)")
    p.add_argument("--user", help="only show this user's projects")

    p = add("search-projects", cmd_search_projects, "Search projects by title/description")
    p.add_argument("--query", required=True)
    p.add_argument("--user", help="limit the search to one user")

    p = add("edit-project", cmd_edit_project, "Edit a project")
    p.add_argument("--project", required=True)
    p.add_argument("--new-title")
    p.add_argument("--description")
    p.add_argument("--due")

    p = add("add-task", cmd_add_task, "Add a task to a project")
    p.add_argument("--project", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--due")
    p.add_argument("--assign", nargs="+", metavar="USER", help="contributors to assign")

    p = add("list-tasks", cmd_list_tasks, "List tasks, filtered by project/user/status")
    p.add_argument("--project")
    p.add_argument("--user", help="tasks this user contributes to")
    p.add_argument("--status", choices=STATUSES)

    p = add("assign-task", cmd_assign_task, "Assign a contributor to a task")
    p.add_argument("--project", required=True)
    p.add_argument("--task", required=True)
    p.add_argument("--user", required=True)

    p = add("complete-task", cmd_complete_task, "Mark a task as complete")
    p.add_argument("--project", required=True)
    p.add_argument("--task", required=True)

    p = add("edit-task", cmd_edit_task, "Edit a task")
    p.add_argument("--project", required=True)
    p.add_argument("--task", required=True)
    p.add_argument("--new-title")
    p.add_argument("--due")

    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    setup_logging(args.verbose)
    try:
        service = TrackerService(JsonStorage(args.data))
        args.func(service, args)
    except TrackerError as exc:
        ui.error(str(exc))
        return 1
    return 0
