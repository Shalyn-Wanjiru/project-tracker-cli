# Project Tracker CLI

A command-line project management tool for a team of developers. Manage **users**, their **projects**, and each project's **tasks** (with contributors), all persisted to a local JSON file.

## Features

- Create and list users
- Add projects to a user, list a user's projects, search projects by title/description
- Add tasks to projects, assign contributors, mark tasks complete
- Edit projects and tasks
- Data persisted to `data/data.json` (atomic writes, friendly error handling)
- Pretty tables via `rich`, flexible date parsing via `python-dateutil`

## Data model

```
User 1 ──── * Project     one-to-many
Project 1 ── * Task       one-to-many
Task * ───── * User       many-to-many (contributors)
```

## Project structure

```
project_tracker/
  models.py      Entity base class + User, Project, Task (inheritance, relationships)
  storage.py     JsonStorage: load/save with error handling
  service.py     TrackerService: business logic, keeps objects and file in sync
  cli.py         argparse subcommands and command handlers
  ui.py          rich table/message rendering
  utils.py       validation, date parsing/formatting, logging setup
  exceptions.py  TrackerError, ValidationError, NotFoundError, StorageError
data/data.json   persisted data (sample data included)
tests/           pytest suite
```

## Setup

Requires Python 3.10+.

**With pipenv**
```bash
pip install pipenv
pipenv install --dev
pipenv shell
```

**With pip**
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

```bash
python -m project_tracker --help
python -m project_tracker <command> --help
```

| Command | Description |
|---|---|
| `add-user --name NAME [--email EMAIL]` | Create a user |
| `list-users` | List users |
| `add-project --user NAME --title TITLE [--description D] [--due DATE]` | Add a project to a user |
| `list-projects [--user NAME]` | List projects, optionally for one user |
| `search-projects --query Q [--user NAME]` | Search title/description |
| `edit-project --project TITLE [--new-title T] [--description D] [--due DATE]` | Edit a project |
| `add-task --project TITLE --title TITLE [--due DATE] [--assign USER ...]` | Add a task |
| `list-tasks [--project P] [--user U] [--status todo\|done]` | List/filter tasks |
| `assign-task --project P --task T --user U` | Add a contributor |
| `complete-task --project P --task T` | Mark a task done |
| `edit-task --project P --task T [--new-title T] [--due DATE]` | Edit a task |

Global options: `--data PATH` (or env `PM_DATA_FILE`) to use a different data file, `-v` for debug logs.

### Example session

```bash
python -m project_tracker add-user --name "Alex"
python -m project_tracker add-user --name "Sam"
python -m project_tracker add-project --user "Alex" --title "CLI Tool" --due 2026-03-01
python -m project_tracker add-task --project "CLI Tool" --title "Implement add-task" --assign Alex Sam
python -m project_tracker complete-task --project "CLI Tool" --task "Implement add-task"
python -m project_tracker list-projects --user "Alex"
python -m project_tracker search-projects --query cli
python -m project_tracker list-tasks --user Sam --status done
```

Names and titles are matched case-insensitively. Project titles are unique across the tracker; task titles are unique within a project.

## Testing

```bash
python -m pytest
```

Tests cover models, JSON storage (including corrupt files), the service layer (validation, persistence, many-to-many), and CLI end-to-end flows.

## Debugging

Run any command with `-v` to see debug logs (file loads/saves, skipped records).

## Git workflow

Work was done on feature branches (e.g. `feature/models`, `feature/cli`) and merged into `main` via pull requests.
