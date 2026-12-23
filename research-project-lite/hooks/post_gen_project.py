#!/usr/bin/env python
"""
This hook is run after cookiecutter finishes creating the project.

It cleans up the project folder (incl. .DS_Store files and __pycache__ folders copied from the template),
makes the first git commit, and installs the git pre-commit hook.
"""

# %% Import
from __future__ import annotations

import os
import shlex
import shutil
import subprocess
from pathlib import Path

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
PROJECT_DIRECTORY = Path.cwd().resolve()
PROJECT_GITIGNORE = PROJECT_DIRECTORY / ".gitignore"
# Protection rules, the same in all three variants (scilaunch's tests check that they stay identical)
LINES_TO_ADD_TO_GITIGNORE = """# Bigger research folders (their contents are ignored, but READMEs at any depth are tracked)
data/**
!data/**/
!data/**/README
!data/**/README.*
literature/pdfs/
literature/**/*.pdf
organization/**
!organization/**/
!organization/**/README
!organization/**/README.*
publications/
results/**
!results/**/
!results/**/README
!results/**/README.*

# Private configs (e.g., passwords, API keys): code/configs/_*.toml, such as _config.toml
code/configs/_*.toml

# Local scilaunch project file: lists the example files of this copy of the project for `scilaunch clean`
.scilaunch

"""

PROJECT_SLUG = "{{ cookiecutter.project_slug }}"
INIT_GIT = {% if cookiecutter.init_git %}True{% else %}False{% endif %}
# Folder scilaunch was called from (empty with plain cookiecutter)
CALLER_DIR = "{{ cookiecutter._caller_dir | replace('\\', '\\\\') | replace('"', '\\"') }}"

BLUE, GREEN, YELLOW, RED, GREY, RESET = "\033[34m", "\033[32m", "\033[33m", "\033[31m", "\033[90m", "\033[0m"
CYAN = "\033[36m"  # shell commands in the final hints


# %% Functions >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o


def remove_junk() -> None:
    """Remove .DS_Store files and __pycache__ folders that were copied from the template (no symlinks followed)."""
    for dirpath, dirnames, filenames in os.walk(PROJECT_DIRECTORY):  # does not descend into symlinked folders
        directory = Path(dirpath)
        if "__pycache__" in dirnames:
            dirnames.remove("__pycache__")
            if not (directory / "__pycache__").is_symlink():
                shutil.rmtree(directory / "__pycache__")
        if ".DS_Store" in filenames and not (directory / ".DS_Store").is_symlink():
            (directory / ".DS_Store").unlink()


def git(*args: str, quiet: bool = False) -> subprocess.CompletedProcess:
    """Run a git command on the repository of the project folder (git -C), and print the command and its output."""
    if not quiet:
        print(f"{GREY}$ git {shlex.join(args)}{RESET}")
    try:
        result = subprocess.run(
            ["git", "-C", str(PROJECT_DIRECTORY), *args], capture_output=True, text=True, check=False
        )
    except OSError as error:  # e.g., git is missing
        return subprocess.CompletedProcess(args, returncode=127, stdout="", stderr=str(error))
    if not quiet and result.returncode == 0 and (result.stdout + result.stderr).strip():
        print((result.stdout + result.stderr).rstrip())
    return result


def git_message(result: subprocess.CompletedProcess) -> str:
    """Return the message of a failed git command."""
    return (result.stderr + result.stdout).strip() or f"git exited with code {result.returncode}"


def git_failure(message: str, remaining: list[str]) -> tuple[str, ...]:
    """Report a failed git step, and return how to finish the git setup by hand (text, commands)."""
    print(f"{RED}\n{message}\n")
    print(f"git failed, so the remaining git steps are skipped (see the next steps below).\n{RESET}")
    return (
        "To finish the git setup, fix the git problem reported above, then run:",
        *remaining,
        "pre-commit install  # (needs pre-commit: pip install pre-commit)",
    )


def git_init_and_commit() -> tuple[str, ...] | None:
    """
    Initialize git (if needed) and make the first commit of the project.

    If a git command fails, print its message and skip the remaining git steps.

    :return: None on success, else how to finish the git setup by hand (text, commands)
    """
    commit = f'git commit -m "Initial commit of {PROJECT_SLUG}"'
    if shutil.which("git") is None:
        print(f"{YELLOW}\ngit is not installed, so the project has no git repository yet.\n{RESET}")
        return (
            "To track the project with git, install git (https://git-scm.com), then run:",
            "git init --initial-branch=main",
            "git add .",
            commit,
            "pre-commit install  # (needs pre-commit: pip install pre-commit)",
        )

    if not (PROJECT_DIRECTORY / ".git").exists():
        print(f"{BLUE}\nActivating git in {PROJECT_SLUG} ...\n{RESET}")
        result = git("init", "--initial-branch=main")
        if result.returncode != 0:  # git < 2.28 has no --initial-branch
            result = git("init")
            if result.returncode == 0:
                git("symbolic-ref", "HEAD", "refs/heads/main")
        if result.returncode != 0:
            return git_failure(git_message(result), ["git init", "git add .", commit])

    # Act only on the repository of the project, never on an enclosing one (if the project lies inside a repository)
    root = git("rev-parse", "--show-toplevel", quiet=True)
    if root.returncode != 0 or Path(root.stdout.strip()).resolve() != PROJECT_DIRECTORY:
        message = (
            git_message(root)
            if root.returncode != 0
            else f"The project folder is not the root of its own git repository (root: {root.stdout.strip()})."
        )
        return git_failure(message, ["git init", "git add .", commit])

    print(f"{BLUE}\nRunning git add . & do first project commit ...\n{RESET}")
    result = git("add", ".")
    if result.returncode != 0:
        return git_failure(git_message(result), ["git add .", commit])
    result = git("commit", "-m", f"Initial commit of {PROJECT_SLUG}")
    if result.returncode != 0:
        return git_failure(git_message(result), [commit])  # the files are staged already
    return None


def install_pre_commit_hook() -> bool:
    """
    Install the git pre-commit hook, if pre-commit or prek is available.

    :return: whether the hook was installed
    """
    tool = shutil.which("pre-commit") or shutil.which("prek")
    if tool is None:
        return False  # the final hints explain how to install it
    print(f"{BLUE}\nInstalling git pre-commit hook ...\n{RESET}")
    try:
        return subprocess.run([tool, "install"], cwd=PROJECT_DIRECTORY, check=False).returncode == 0
    except OSError as error:
        print(f"{RED}{error}{RESET}")
        return False


def caller_relative_path(path: Path) -> str:
    """Return the path relative to the directory scilaunch (or cookiecutter) was called from, if it lies within."""
    # scilaunch passes its working directory (this hook runs in the project folder). Otherwise, use the calling shell's
    # working directory, which is stale if cookiecutter was started from another program with a different one.
    caller_dir = CALLER_DIR or os.environ.get("PWD")
    if caller_dir:
        try:
            path = path.relative_to(Path(caller_dir).resolve())
        except ValueError:
            pass  # outside the calling directory: keep the absolute path
    return shlex.quote(str(path))


def print_step(text: str, *commands: str) -> None:
    """Print a next step for the user: what to do, and the shell commands for it (indented and colored)."""
    print(text)
    if commands:
        print()
        for command in commands:
            command, _, comment = command.partition("  # ")
            print(f"    {CYAN}{command}{RESET}" + (f"  {GREY}# {comment}{RESET}" if comment else ""))
    print()


# %% __main__  >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o

if __name__ == "__main__":
    # Remove .DS_Store files and __pycache__ folders that cookiecutter copied from the template
    remove_junk()

    # Remove license file if not open source
    if "I will add one later" in "{{ cookiecutter.open_source_license }}":
        (PROJECT_DIRECTORY / "LICENSE").unlink()

    # Remove all empty *_FILES
    print("\nRemoving empty placeholder files *_FILES from folders ...")
    for file_to_delete in Path(PROJECT_DIRECTORY).glob("**/*_FILES"):
        file_to_delete.unlink()

    # Add lines to .gitignore
    print("\nAdding project specific lines to .gitignore ...")
    with open(PROJECT_GITIGNORE, "r+") as f:
        file_content = f.read()
        f.seek(0, 0)
        f.write(LINES_TO_ADD_TO_GITIGNORE + file_content)

    pre_commit_installed, git_step = True, None
    if INIT_GIT:
        git_step = git_init_and_commit()
        if git_step is None:
            pre_commit_installed = install_pre_commit_hook()
    # Without git, .gitignore and .pre-commit-config.yaml stay: they protect data and secrets once git is set up later

    # Next steps (all commands are meant to be run in the project folder)
    print(f"{GREEN}\n\nI am done creating the new research project in: {PROJECT_DIRECTORY}\n{RESET}")
    print_step("To enter your new project, run:", f"cd {caller_relative_path(PROJECT_DIRECTORY)}")
    if git_step is not None:
        print_step(*git_step)
    if not pre_commit_installed:
        print_step(
            "To prevent secrets from leaking into the repository, install pre-commit and activate its git hook:",
            "pip install pre-commit",
            "pre-commit install",
        )
    print_step("The READMEs have sections for you to fill in. To list them, run:", "scilaunch readme")

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
