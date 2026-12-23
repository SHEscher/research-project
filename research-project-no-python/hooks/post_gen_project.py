#!/usr/bin/env python
"""
This hook is run after cookiecutter finishes creating the project.

It cleans up the project folder (incl. .DS_Store files and __pycache__ folders copied from the template),
tags the example files in the project file .scilaunch (for `scilaunch clean`), makes the first git commit
(without the example files), and installs the git pre-commit hook.
"""

# %% Import
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
from datetime import date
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
# Folders whose contents the lines above ignore (apart from READMEs): example files in them never reach git
GIT_IGNORED_DIRS = tuple(
    line.removesuffix("**")
    for line in LINES_TO_ADD_TO_GITIGNORE.splitlines()
    if line and not line.startswith(("#", "!")) and line.endswith(("/", "/**"))
)

PROJECT_SLUG = "{{ cookiecutter.project_slug }}"
INIT_GIT = {% if cookiecutter.init_git %}True{% else %}False{% endif %}
# Folder scilaunch was called from (empty with plain cookiecutter)
CALLER_DIR = "{{ cookiecutter._caller_dir | replace('\\', '\\\\') | replace('"', '\\"') }}"

# Example files of the template: listed (with hashes) in the project file .scilaunch, left out of the first commit,
# and removable in stages with `scilaunch clean` (glob patterns relative to the project root).
# Git ignores .scilaunch: the list only applies to this copy of the project (clones have no example files)
MANIFEST = PROJECT_DIRECTORY / ".scilaunch"
# Folder of this template variant (from cookiecutter), for the template version and commit in .scilaunch
TEMPLATE_DIR = Path({{ cookiecutter.get("_repo_dir", "") | tojson }})
MANIFEST_HEADER = (
    "# scilaunch project file: https://github.com/SHEscher/scilaunch\n"
    "# [[examples]] lists the example files of the project template (path = SHA-256 at creation).\n"
    "# Run `scilaunch clean` to review and delete them. Remove an entry to keep a file as your own.\n"
    "# [[notes]] marks the note about them in README.md (SHA-256 of its text), removed once they are gone.\n"
)
# The note about the example files in README.md, between marker lines (found the same way by scilaunch's clean.py)
EXAMPLES_NOTE = re.compile(
    r"^[ \t]*<!--[ \t]*scilaunch:examples[ \t]*-->[ \t]*\r?\n(.*?)^[ \t]*<!--[ \t]*/scilaunch:examples[ \t]*-->",
    re.MULTILINE | re.DOTALL,
)
EXAMPLE_STAGES = [
    {
        "stage": "Example data",
        "description": "BIDS-formatted example neuroimaging data (git-ignored)",
        "files": ["data/sub-*/**/*", "data/derivatives/**/*", "data/participants.*", "data/dataset_description.json"],
        "dirs": ["data/sub-*", "data/derivatives"],  # removed when empty after cleaning
    },
    {
        "stage": "Example literature",
        "description": "Example BibTeX files and an example PDF",
        "files": ["literature/PUBLICATION_*.bib", "literature/pdfs/Gorgolewski2016.pdf"],
        "dirs": [],
    },
]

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


def toml_str(value: str) -> str:
    """Return a string as TOML basic string (JSON string escapes are valid in TOML)."""
    return json.dumps(value)


def collect_examples() -> list[dict]:
    """Return the stages of example files, with the SHA-256 hash of each file, and the example directories."""
    stages = []
    for stage in EXAMPLE_STAGES:
        files = sorted(
            {
                path.relative_to(PROJECT_DIRECTORY).as_posix()
                for pattern in stage["files"]
                for path in PROJECT_DIRECTORY.glob(pattern)
                if path.is_file() and path.name != ".DS_Store"
            }
        )
        dirs = sorted(
            {
                path.relative_to(PROJECT_DIRECTORY).as_posix()
                for pattern in stage["dirs"]
                for path in PROJECT_DIRECTORY.glob(pattern)
                if path.is_dir()
            }
        )
        hashes = {file: hashlib.sha256((PROJECT_DIRECTORY / file).read_bytes()).hexdigest() for file in files}
        stages.append({**stage, "files": hashes, "dirs": dirs})
    return stages


def examples_note_hash() -> str | None:
    """Return the SHA-256 hash of the note about the example files in README.md (None if its markers are missing)."""
    match = EXAMPLES_NOTE.search((PROJECT_DIRECTORY / "README.md").read_text(encoding="utf-8"))
    if match is None:
        return None
    # The normalization (whitespace collapsed) must match note_hash() in scilaunch's clean.py
    return hashlib.sha256(" ".join(match.group(1).split()).encode("utf-8")).hexdigest()


def template_version() -> tuple[str, str]:
    """Return the version of the template (from its bumpver.toml) and its git commit (empty strings if unknown)."""
    root = TEMPLATE_DIR.parent  # the template repository, which holds the variants
    try:
        match = re.search(r'^current_version = "([^"]+)"', (root / "bumpver.toml").read_text(encoding="utf-8"), re.M)
    except OSError:  # e.g., cookiecutter was run on a single variant folder
        match = None
    commit = ""
    if (root / ".git").exists() and shutil.which("git"):
        try:
            result = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True)
            commit = result.stdout.strip() if result.returncode == 0 else ""
        except OSError:
            pass
    return (match.group(1) if match else ""), commit


def write_manifest(stages: list[dict], note_sha: str | None) -> None:
    """
    Write the project file .scilaunch, which tags the example files for `scilaunch clean`.

    With `note_sha`, it also lists the note about the example files in README.md, which `scilaunch clean` removes
    once no example files are left.
    """
    lines = [
        MANIFEST_HEADER,
        "[template]",
        'name = "research-project (no python)"',
        f"created = {toml_str(date.today().isoformat())}",
    ]
    version, commit = template_version()
    lines += [f"version = {toml_str(version)}"] if version else []
    lines += [f"commit = {toml_str(commit)}"] if commit else []
    lines.append("")
    for stage in stages:
        if not stage["files"]:
            continue
        lines += [
            "[[examples]]",
            f"stage = {toml_str(stage['stage'])}",
            f"description = {toml_str(stage['description'])}",
            f"dirs = [{', '.join(toml_str(d) for d in stage['dirs'])}]",
            "",
            "[examples.files]",
            *(f"{toml_str(file)} = {toml_str(sha)}" for file, sha in stage["files"].items()),
            "",
        ]
    if note_sha is not None:
        lines += ["[[notes]]", 'file = "README.md"', f"sha256 = {toml_str(note_sha)}", ""]
    MANIFEST.write_text("\n".join(lines), encoding="utf-8")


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


def manual_git_commands(untracked: list[str]) -> list[str]:
    """
    Return the commands to set up git by hand: init, add, untrack the example files, commit, install pre-commit.

    Only example files outside the git-ignored folders need to be untracked (e.g., not the example data).
    """
    committable = [file for file in untracked if not file.startswith(GIT_IGNORED_DIRS)]
    commands = ["git init --initial-branch=main", "git add ."]
    if committable:
        commands.append(shlex.join(["git", "rm", "--cached", "--quiet", "--ignore-unmatch", "--", *committable]))
    return [
        *commands,
        f'git commit -m "Initial commit of {PROJECT_SLUG}"',
        "pre-commit install  # (needs pre-commit: pip install pre-commit)",
    ]


def git_init_and_commit(untracked: list[str]) -> tuple[str, ...] | None:
    """
    Initialize git (if needed) and make the first commit of the project, leaving the given files untracked.

    If a git command fails, print its message and skip the remaining git steps.

    :return: None on success, else how to finish the git setup by hand (text, commands)
    """
    commands = manual_git_commands(untracked)  # for the next steps, if a git step fails
    setup, commit = commands[:-1], commands[-2]  # without pre-commit install
    if shutil.which("git") is None:
        print(f"{YELLOW}\ngit is not installed, so the project has no git repository yet.\n{RESET}")
        return ("To track the project with git, install git (https://git-scm.com), then run:", *commands)

    if not (PROJECT_DIRECTORY / ".git").exists():
        print(f"{BLUE}\nActivating git in {PROJECT_SLUG} ...\n{RESET}")
        result = git("init", "--initial-branch=main")
        if result.returncode != 0:  # git < 2.28 has no --initial-branch
            result = git("init")
            if result.returncode == 0:
                git("symbolic-ref", "HEAD", "refs/heads/main")
        if result.returncode != 0:
            return git_failure(git_message(result), setup)

    # Act only on the repository of the project, never on an enclosing one (if the project lies inside a repository)
    root = git("rev-parse", "--show-toplevel", quiet=True)
    if root.returncode != 0 or Path(root.stdout.strip()).resolve() != PROJECT_DIRECTORY:
        message = (
            git_message(root)
            if root.returncode != 0
            else f"The project folder is not the root of its own git repository (root: {root.stdout.strip()})."
        )
        return git_failure(message, setup)

    print(f"{BLUE}\nRunning git add . & do first project commit (without the example files) ...\n{RESET}")
    result = git("add", ".")
    if result.returncode != 0:
        return git_failure(git_message(result), setup[1:])
    if untracked:
        result = git("rm", "--cached", "--quiet", "--ignore-unmatch", "--", *untracked, quiet=True)
        if result.returncode != 0:
            print(f"{YELLOW}\nThe example files could not be left out of the first commit:")
            print(f"{git_message(result)}{RESET}")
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

    # Tag the example files (before anything else changes them)
    example_stages = collect_examples()
    write_manifest(example_stages, note_sha=examples_note_hash())

    pre_commit_installed, git_step = True, None
    if INIT_GIT:
        git_step = git_init_and_commit([file for stage in example_stages for file in stage["files"]])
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
    print_step(
        "Some project files contain TODOs for you (e.g., the co-authors in CITATION.cff),\n"
        "and the READMEs have sections for you to fill in. To list them, run:",
        "scilaunch todo",
        "scilaunch readme",
    )
    print_step(
        "The template comes with example files (data and literature).\n"
        "After orientation, review and delete them by running:",
        "scilaunch clean",
    )

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
