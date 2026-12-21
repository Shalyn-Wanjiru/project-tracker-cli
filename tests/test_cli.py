import pytest

from project_tracker.cli import main


def run(data_file, *args):
    return main(["--data", str(data_file), *args])


def test_end_to_end_workflow(data_file, capsys):
    assert run(data_file, "add-user", "--name", "Alex") == 0
    assert run(data_file, "add-project", "--user", "Alex", "--title", "CLI Tool") == 0
    assert run(data_file, "add-task", "--project", "CLI Tool", "--title", "Implement add-task") == 0
    assert run(data_file, "assign-task", "--project", "CLI Tool",
               "--task", "Implement add-task", "--user", "Alex") == 0
    assert run(data_file, "complete-task", "--project", "CLI Tool",
               "--task", "Implement add-task") == 0
    capsys.readouterr()

    assert run(data_file, "list-tasks", "--user", "Alex", "--status", "done") == 0
    out = capsys.readouterr().out
    assert "Implement" in out and "done" in out


def test_list_projects_for_user(data_file, capsys):
    run(data_file, "add-user", "--name", "Alex")
    run(data_file, "add-project", "--user", "Alex", "--title", "Alpha")
    capsys.readouterr()
    assert run(data_file, "list-projects", "--user", "Alex") == 0
    assert "Alpha" in capsys.readouterr().out


def test_unknown_user_returns_error_code(data_file, capsys):
    assert run(data_file, "add-project", "--user", "Ghost", "--title", "X") == 1
    assert "not found" in capsys.readouterr().err


def test_edit_without_changes_is_an_error(data_file):
    run(data_file, "add-user", "--name", "Alex")
    run(data_file, "add-project", "--user", "Alex", "--title", "P")
    assert run(data_file, "edit-project", "--project", "P") == 1


def test_corrupt_data_file_reports_error(data_file, capsys):
    data_file.write_text("garbage")
    assert run(data_file, "list-users") == 1
    err = " ".join(capsys.readouterr().err.split())  # rich may wrap long paths
    assert "not valid JSON" in err


def test_missing_required_args_exits(data_file):
    with pytest.raises(SystemExit) as exc:
        run(data_file, "add-user")
    assert exc.value.code == 2


def test_rich_markup_in_names_is_safe(data_file, capsys):
    run(data_file, "add-user", "--name", "[bold]Eve[/bold]")
    capsys.readouterr()
    run(data_file, "list-users")
    assert "[bold]Eve[/bold]" in capsys.readouterr().out
