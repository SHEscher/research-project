"""
Code that the hooks of all template variants share (research-project-*/hooks/*.py).

Each pre- and post-generation hook imports this module from the folder shared/ of the template repository, which
holds the variant folders. A hook finds this folder through cookiecutter's `_repo_dir` (the folder of its variant),
since cookiecutter runs the hook from a temporary file.

cookiecutter renders the hooks with Jinja, but not this file: values of template variables are passed to the
functions as arguments. Variant-specific parts stay in the hooks: the template variables, the example files of a
variant (`EXAMPLE_STAGES`), the environment setup of the comprehensive variant, and the next steps.

Like the hooks, this module runs with the caller's Python, uses only the standard library, and runs in the new
project folder (the working directory of all hooks).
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
import sys
from datetime import date
from pathlib import Path, PurePosixPath

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
PROJECT_DIRECTORY = Path.cwd().resolve()  # cookiecutter runs the hooks in the new project folder
PROJECT_GITIGNORE = PROJECT_DIRECTORY / ".gitignore"

BLUE, GREEN, YELLOW, RED, GREY, RESET = "\033[34m", "\033[32m", "\033[33m", "\033[31m", "\033[90m", "\033[0m"
CYAN = "\033[36m"  # shell commands in the final hints

# The project slug names the project folder (and the Python package of the comprehensive variant)
MODULE_REGEX = r"^[_a-zA-Z][_a-zA-Z0-9]*$"

# Protection rules, put on top of the project's .gitignore by the post-generation hooks of all variants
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

# Local list of the example files of this copy of the project, for `scilaunch clean`
# (the project file .scilaunch is committed: it records the template and its version)
.scilaunch.examples

"""
# Folders whose contents the lines above ignore (apart from READMEs): example files in them never reach git
GIT_IGNORED_DIRS = tuple(
    line.removesuffix("**")
    for line in LINES_TO_ADD_TO_GITIGNORE.splitlines()
    if line and not line.startswith(("#", "!")) and line.endswith(("/", "/**"))
)

# The project file .scilaunch records the template (name, version, commit); it is committed with the project.
# The local file .scilaunch.examples lists the example files of the template (with hashes): they are left out of the
# first commit, and removable in stages with `scilaunch clean`. Git ignores it: the list only applies to this copy of
# the project (clones have no example files). Its header comments are the same as those that scilaunch's clean.py
# writes when it updates the file.
MANIFEST = PROJECT_DIRECTORY / ".scilaunch"
MANIFEST_HEADER = "# scilaunch project file: https://github.com/SHEscher/scilaunch\n"
EXAMPLES_FILE = PROJECT_DIRECTORY / ".scilaunch.examples"
EXAMPLES_FILE_HEADER = (
    "# Example files of this copy of the project, for `scilaunch clean` (git ignores this file):\n"
    "# https://github.com/SHEscher/scilaunch\n"
)
EXAMPLES_HEADER = (
    "# [[examples]] lists the example files of the project template (path = SHA-256 at creation).\n"
    "# Run `scilaunch clean` to review and delete them. Remove an entry to keep a file as your own.\n"
)
NOTES_HEADER = (
    "# [[notes]] marks the notes about them (e.g., in README.md; SHA-256 of their text), removed once they are gone.\n"
)
# A note about the example files, between marker lines (found the same way by scilaunch's clean.py): HTML comments
# (e.g., in README.md) or %-comment lines (e.g., around the example entry of the project's BibTeX file)
EXAMPLES_NOTE = re.compile(
    r"^[ \t]*(?:<!--[ \t]*scilaunch:examples[ \t]*-->|%[ \t]*scilaunch:examples)[ \t]*\r?\n(.*?)"
    r"^[ \t]*(?:<!--[ \t]*/scilaunch:examples[ \t]*-->|%[ \t]*/scilaunch:examples)",
    re.MULTILINE | re.DOTALL,
)


# %% Functions >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o


def run(cmd: list[str], capture: bool = False) -> subprocess.CompletedProcess:
    """
    Run a command in the project directory, without raising an error if it fails or cannot be started.

    :param capture: hide the command from the output, and return its output instead of printing it
    :return: the finished process (return code 127 if the command could not be started at all)
    """
    if not capture:
        print(f"{GREY}$ {' '.join(cmd)}{RESET}")
    try:
        return subprocess.run(cmd, cwd=PROJECT_DIRECTORY, check=False, capture_output=capture, text=True)
    except OSError as error:  # e.g., the executable is missing
        if not capture:
            print(f"{RED}{error}{RESET}")
        return subprocess.CompletedProcess(cmd, returncode=127, stdout="", stderr=str(error))


# Checks before the project is created (pre-generation hooks)


def check_slug(slug: str, what: str = "name") -> None:
    """
    Stop (cancel the project) if the project slug is not a valid Python module name.

    :param slug: the project slug (typed by hand, it can be anything)
    :param what: what the slug must be, for the error message (e.g., 'Python module name')
    """
    if not re.match(MODULE_REGEX, slug):
        print(
            f"{RED}ERROR: The project slug ({slug}) is not a valid {what}. "
            f"Use only letters, digits and _ (no spaces or -), and do not start with a digit.{RESET}"
        )
        sys.exit(1)  # cancels the project


def find_python(version: str) -> str | None:
    """Return the path of a Python interpreter with the given version (e.g., '3.13'), or None if there is none."""
    if f"{sys.version_info.major}.{sys.version_info.minor}" == version:
        return sys.executable
    candidates = [[python] for python in [shutil.which(f"python{version}")] if python]
    if os.name == "nt" and (launcher := shutil.which("py")):  # Windows has no pythonX.Y, but the py launcher
        candidates.append([launcher, f"-{version}"])
    for cmd in candidates:  # check that the candidate runs (e.g., a pyenv shim of an inactive version does not)
        result = run([*cmd, "-c", "import sys; print(sys.executable)"], capture=True)
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    return None


def find_executable(package_manager: str, python_version: str) -> str | None:
    """Return the executable of the given package manager (for pip: the Python interpreter), if installed."""
    if package_manager == "conda":
        return os.environ.get("CONDA_EXE") or shutil.which("conda")
    if package_manager == "pip":
        return find_python(python_version)
    return shutil.which(package_manager)


def install_hint(package_manager: str, python_version: str) -> str:
    """Return how to install the given package manager (for pip: the Python version)."""
    return {
        "pixi": "Install pixi: https://pixi.sh",
        "uv": "Install uv: https://docs.astral.sh/uv/getting-started/installation/",
        "conda": "Install conda (e.g., miniforge): https://conda-forge.org/download/",
        "pip": (
            f"Install Python {python_version}, so that `py -{python_version}` (Windows) "
            f"or `python{python_version}` (macOS, Linux) finds it."
        ),
    }[package_manager]


def continue_without_environment() -> bool:
    """Ask whether to create the project without setting up its environment (no, if there is no terminal)."""
    if not sys.stdin.isatty():
        return False
    try:
        answer = input("Continue without setting up the environment? You can do this later (see README.md) [y/N]: ")
    except EOFError:
        return False
    return answer.strip().lower() in {"y", "yes"}


def check_package_manager(package_manager: str, python_version: str) -> None:
    """Stop if the chosen package manager is missing, unless the user continues without setting up the environment."""
    if package_manager == "none" or find_executable(package_manager, python_version) is not None:
        return
    missing = f"The package manager '{package_manager}'"
    if package_manager == "pip":
        missing = f"Python {python_version} (for pip)"
    hint = install_hint(package_manager, python_version)
    print(f"{YELLOW}\n{missing} is not available on your machine.\n{hint}{RESET}", flush=True)
    if not continue_without_environment():
        print(f"{RED}\nAborted. Run again after the installation, or choose another package manager.{RESET}\n")
        sys.exit(1)


# Clean up the new project folder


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


def remove_placeholder_files() -> None:
    """Remove the empty placeholder files *_FILES, which only keep empty folders in the template."""
    print("\nRemoving empty placeholder files *_FILES from folders ...")
    for file_to_delete in PROJECT_DIRECTORY.glob("**/*_FILES"):
        file_to_delete.unlink()


def add_protection_rules() -> None:
    """Put the protection rules (LINES_TO_ADD_TO_GITIGNORE) on top of the project's .gitignore."""
    print("\nAdding project specific lines to .gitignore ...")
    with open(PROJECT_GITIGNORE, "r+") as f:
        file_content = f.read()
        f.seek(0, 0)
        f.write(LINES_TO_ADD_TO_GITIGNORE + file_content)


# Example files and the project file .scilaunch


def toml_str(value: str) -> str:
    """Return a string as TOML basic string (JSON string escapes are valid in TOML)."""
    return json.dumps(value)


def collect_examples(example_stages: list[dict]) -> list[dict]:
    """
    Return the stages of example files, with the SHA-256 hash of each file, and the example directories.

    :param example_stages: the stages of the variant, with glob patterns (relative to the project root) of their
                           "files" and of their "dirs" (removed by `scilaunch clean` when emptied)
    """
    stages = []
    for stage in example_stages:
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


def note_hashes(files: list[str]) -> list[tuple[str, str]]:
    """
    Return the notes about the example files: (file, SHA-256 hash of the note) for each file that has one.

    :param files: files that may hold a note between marker lines (see EXAMPLES_NOTE), relative to the project root
    """
    notes = []
    for file in files:
        path = PROJECT_DIRECTORY / file
        match = EXAMPLES_NOTE.search(path.read_text(encoding="utf-8")) if path.is_file() else None
        if match is not None:
            # The normalization (whitespace collapsed) must match note_hash() in scilaunch's clean.py
            notes.append((file, hashlib.sha256(" ".join(match.group(1).split()).encode("utf-8")).hexdigest()))
    return notes


def template_version(template_dir: Path) -> tuple[str, str]:
    """
    Return the version of the template (from its bumpver.toml) and its git commit (empty strings if unknown).

    :param template_dir: folder of the template variant (cookiecutter's `_repo_dir`)
    """
    root = template_dir.parent  # the template repository, which holds the variants
    try:
        match = re.search(r'^current_version = "([^"]+)"', (root / "bumpver.toml").read_text(encoding="utf-8"), re.M)
    except OSError:  # e.g., bumpver.toml is missing in a copy of the template
        match = None
    commit = ""
    if (root / ".git").exists() and shutil.which("git"):
        result = run(["git", "-C", str(root), "rev-parse", "HEAD"], capture=True)
        commit = result.stdout.strip() if result.returncode == 0 else ""
    return (match.group(1) if match else ""), commit


def write_project_file(template_name: str, template_dir: Path) -> None:
    """
    Write the project file .scilaunch, which records the template (committed with the project).

    :param template_name: name of the template variant, e.g., 'research-project (comprehensive)'
    :param template_dir: folder of the template variant (cookiecutter's `_repo_dir`), for its version and commit
    """
    lines = [
        MANIFEST_HEADER,
        "[template]",
        f"name = {toml_str(template_name)}",
        f"created = {toml_str(date.today().isoformat())}",
    ]
    version, commit = template_version(template_dir)
    lines += [f"version = {toml_str(version)}"] if version else []
    lines += [f"commit = {toml_str(commit)}"] if commit else []
    MANIFEST.write_text("\n".join([*lines, ""]), encoding="utf-8")


def write_examples_file(stages: list[dict], notes: list[tuple[str, str]]) -> None:
    """
    Write the local file .scilaunch.examples, which lists the example files for `scilaunch clean` (git ignores it).

    No file is written for a project without example files and notes.

    :param stages: the stages of example files (see collect_examples()); empty for a project without them
    :param notes: (file, hash) of the notes about the example files (see note_hashes()), which `scilaunch clean`
                  removes once no example files are left
    """
    stages = [stage for stage in stages if stage["files"]]
    if not stages and not notes:
        return
    header = EXAMPLES_FILE_HEADER + (EXAMPLES_HEADER if stages else "") + (NOTES_HEADER if notes else "")
    lines = [header]
    for stage in stages:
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
    for file, sha in notes:
        lines += ["[[notes]]", f"file = {toml_str(file)}", f"sha256 = {toml_str(sha)}", ""]
    EXAMPLES_FILE.write_text("\n".join(lines), encoding="utf-8")


def remove_examples(stages: list[dict]) -> None:
    """
    Remove the example files (for a project without them), and the example folders that this empties.

    Like `scilaunch clean`, it removes the folders in (or below) the "dirs" of a stage that held a removed file,
    bottom-up, if nothing is left in them. Other folders stay, even if they are empty now (e.g., literature/pdfs/).

    :param stages: the stages of example files (see collect_examples())
    """
    print("\nRemoving the example files ...")
    for stage in stages:
        emptied = set()  # folders that held a removed file, up to the listed example folder
        for file in stage["files"]:
            (PROJECT_DIRECTORY / file).unlink()
            folder = PurePosixPath(file).parent
            for top in map(PurePosixPath, stage["dirs"]):
                if folder.is_relative_to(top):
                    emptied.update([folder, *(parent for parent in folder.parents if parent.is_relative_to(top))])
        for folder in sorted(emptied, key=lambda f: len(f.parts), reverse=True):  # bottom-up
            path = PROJECT_DIRECTORY / folder
            if path.is_dir() and not path.is_symlink() and not any(path.iterdir()):
                path.rmdir()


def remove_examples_note() -> None:
    """Remove the note about the example files from README.md, incl. its marker lines (for a project without them)."""
    readme = PROJECT_DIRECTORY / "README.md"
    with open(readme, encoding="utf-8", newline="") as f:  # newline="": keep the line endings
        text = f.read()
    match = EXAMPLES_NOTE.search(text)
    if match is None:
        return
    # Cut out the lines of the note, and leave one blank line where the two sides meet (as `scilaunch clean` does)
    before = text[: match.start()].splitlines(keepends=True)
    after = text[match.end() :].splitlines(keepends=True)  # starts with the rest of the closing marker line
    while before and not before[-1].strip():
        before.pop()
    while after and not after[0].strip():
        after.pop(0)
    if before and after:
        before.append("\r\n" if before[-1].endswith("\r\n") else "\n")
    with open(readme, "w", encoding="utf-8", newline="") as f:
        f.write("".join(before + after))


# git


def git(*args: str, quiet: bool = False) -> subprocess.CompletedProcess:
    """Run a git command on the repository of the project folder (git -C), and print the command and its output."""
    if not quiet:
        print(f"{GREY}$ git {shlex.join(args)}{RESET}")
    result = run(["git", "-C", str(PROJECT_DIRECTORY), *args], capture=True)
    if not quiet and result.returncode == 0 and (result.stdout + result.stderr).strip():
        print((result.stdout + result.stderr).rstrip())
    return result


def git_message(result: subprocess.CompletedProcess) -> str:
    """Return the message of a failed git command."""
    return (result.stderr + result.stdout).strip() or f"git exited with code {result.returncode}"


def git_failure(message: str, remaining: list[str], pre_commit_install: str) -> tuple[str, ...]:
    """
    Report a failed git step, and return how to finish the git setup by hand (text, commands).

    :param remaining: the git commands that are left to run
    :param pre_commit_install: the command that installs the git pre-commit hook (added at the end)
    """
    print(f"{RED}\n{message}\n")
    print(f"git failed, so the remaining git steps are skipped (see the next steps below).\n{RESET}")
    return (
        "To finish the git setup, fix the git problem reported above, then run:",
        *remaining,
        pre_commit_install,
    )


def manual_git_commands(project_slug: str, untracked: list[str], pre_commit_install: str) -> list[str]:
    """
    Return the commands to set up git by hand: init, add, untrack the example files, commit, install pre-commit.

    Only example files outside the git-ignored folders need to be untracked (e.g., not the example data).

    :param untracked: the example files, which stay out of the first commit
    :param pre_commit_install: the command that installs the git pre-commit hook (the last command)
    """
    committable = [file for file in untracked if not file.startswith(GIT_IGNORED_DIRS)]
    commands = ["git init --initial-branch=main", "git add ."]
    if committable:
        commands.append(shlex.join(["git", "rm", "--cached", "--quiet", "--ignore-unmatch", "--", *committable]))
    return [*commands, f'git commit -m "Initial commit of {project_slug}"', pre_commit_install]


def git_init_and_commit(project_slug: str, untracked: list[str], pre_commit_install: str) -> tuple[str, ...] | None:
    """
    Initialize git (if needed) and make the first commit of the project, leaving the given files untracked.

    If a git command fails, print its message and skip the remaining git steps.

    :param untracked: the example files, which stay out of the first commit (empty if there are none)
    :param pre_commit_install: the command that installs the git pre-commit hook (for the steps to finish by hand)
    :return: None on success, else how to finish the git setup by hand (text, commands)
    """
    commands = manual_git_commands(project_slug, untracked, pre_commit_install)  # for the next steps, on failure
    setup, commit = commands[:-1], commands[-2]  # without pre-commit install (added by git_failure)
    if shutil.which("git") is None:
        print(f"{YELLOW}\ngit is not installed, so the project has no git repository yet.\n{RESET}")
        return ("To track the project with git, install git (https://git-scm.com), then run:", *commands)

    if not (PROJECT_DIRECTORY / ".git").exists():
        print(f"{BLUE}\nActivating git in {project_slug} ...\n{RESET}")
        result = git("init", "--initial-branch=main")
        if result.returncode != 0:  # git < 2.28 has no --initial-branch
            result = git("init")
            if result.returncode == 0:
                git("symbolic-ref", "HEAD", "refs/heads/main")
        if result.returncode != 0:
            return git_failure(git_message(result), setup, pre_commit_install)

    # Act only on the repository of the project, never on an enclosing one (if the project lies inside a repository)
    root = git("rev-parse", "--show-toplevel", quiet=True)
    if root.returncode != 0 or Path(root.stdout.strip()).resolve() != PROJECT_DIRECTORY:
        message = (
            git_message(root)
            if root.returncode != 0
            else f"The project folder is not the root of its own git repository (root: {root.stdout.strip()})."
        )
        return git_failure(message, setup, pre_commit_install)

    without_examples = " (without the example files)" if untracked else ""
    print(f"{BLUE}\nRunning git add . & do first project commit{without_examples} ...\n{RESET}")
    result = git("add", ".")
    if result.returncode != 0:
        return git_failure(git_message(result), setup[1:], pre_commit_install)
    if untracked:
        result = git("rm", "--cached", "--quiet", "--ignore-unmatch", "--", *untracked, quiet=True)
        if result.returncode != 0:
            print(f"{YELLOW}\nThe example files could not be left out of the first commit:")
            print(f"{git_message(result)}{RESET}")
    result = git("commit", "-m", f"Initial commit of {project_slug}")
    if result.returncode != 0:
        return git_failure(git_message(result), [commit], pre_commit_install)  # the files are staged already
    return None


def install_pre_commit_hook(python: Path | None = None) -> bool:
    """
    Install the git pre-commit hook.

    Use pre-commit from the project environment (if given), or else pre-commit or prek on the PATH.

    :param python: Python executable of the project environment (comprehensive variant)
    :return: whether the hook was installed
    """
    if python is not None and run([str(python), "-m", "pre_commit", "--version"], capture=True).returncode == 0:
        cmd = [str(python), "-m", "pre_commit", "install"]
    elif tool := shutil.which("pre-commit") or shutil.which("prek"):
        cmd = [tool, "install"]
    else:
        return False  # the final hints explain how to install it
    print(f"{BLUE}\nInstalling git pre-commit hook ...\n{RESET}")
    return run(cmd).returncode == 0


# Next steps for the user


def caller_relative_path(path: Path, caller_dir: str) -> str:
    """
    Return the path relative to the directory scilaunch (or cookiecutter) was called from, if it lies within.

    :param caller_dir: the folder scilaunch was called from (`_caller_dir`, empty with plain cookiecutter)
    """
    # scilaunch passes its working directory (the hooks run in the project folder). Otherwise, use the calling shell's
    # working directory, which is stale if cookiecutter was started from another program with a different one.
    caller_dir = caller_dir or os.environ.get("PWD", "")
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


# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
