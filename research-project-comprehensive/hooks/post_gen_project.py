#!/usr/bin/env python
"""
This hook is run after cookiecutter finishes creating the project.

It cleans up the project folder (incl. .DS_Store files and __pycache__ folders copied from the template),
tags the template's example files in the project file .scilaunch,
sets up the project environment with the chosen package manager (and a Jupyter kernel, if Jupyter is the chosen
notebook tool), makes the first git commit
(incl. lock files, without the example files), and installs the git pre-commit hook (secret scanning).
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
from pathlib import Path

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
PROJECT_DIRECTORY = Path.cwd().resolve()
PROJECT_GITIGNORE = PROJECT_DIRECTORY / ".gitignore"
LINES_TO_ADD_TO_GITIGNORE = """# Bigger research folders (their contents are ignored, but their READMEs are tracked)
data/*
!data/README.md
literature/pdfs/
organization/*
!organization/README.md
publications/
results/*
!results/README.md

# Private configs (e.g., passwords, API keys): code/configs/_*.toml, such as _config.toml
code/configs/_*.toml

"""

PROJECT_SLUG = "{{ cookiecutter.project_slug }}"
PACKAGE_MANAGER = "{{ cookiecutter.package_manager }}"
PYTHON_VERSION = "{{ cookiecutter.python_version }}"
NOTEBOOK = "{{ cookiecutter.notebook }}"
# Example notebook per notebook tool (the marimo notebook must not be named like the package, it would shadow it)
NOTEBOOK_FILES = {
    "marimo": f"code/notebooks/explore_{PROJECT_SLUG}.py",
    "jupyter": f"code/notebooks/{PROJECT_SLUG}.ipynb",
}
INIT_GIT = {% if cookiecutter.init_git %}True{% else %}False{% endif %}

# Example files of the template: listed (with hashes) in the project file .scilaunch, left out of the first commit,
# and removable in stages with `scilaunch clean` (glob patterns relative to the project root)
MANIFEST = PROJECT_DIRECTORY / ".scilaunch"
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
    {
        "stage": "Example code",
        "description": "Example modules (main.py, notebook, R script, tests & the subpackages stay)",
        "files": [
            f"code/{PROJECT_SLUG}/preprocessing/freesurfer.py",
            f"code/{PROJECT_SLUG}/modeling/glm.py",
            f"code/{PROJECT_SLUG}/datavisualization/plot_image.py",
        ],
        "dirs": [],
    },
]

BLUE, GREEN, YELLOW, RED, GREY, RESET = "\033[34m", "\033[32m", "\033[33m", "\033[31m", "\033[90m", "\033[0m"
CYAN = "\033[36m"  # shell commands in the final hints
# Prefix to run a command in the project environment without activating it
RUN_PREFIX = {"pixi": "pixi run ", "uv": "uv run "}.get(PACKAGE_MANAGER, "")


# %% Functions >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o


def run(cmd: list[str], capture: bool = False) -> subprocess.CompletedProcess:
    """Run a command in the project directory (without raising an error if it fails)."""
    if not capture:
        print(f"{GREY}$ {' '.join(cmd)}{RESET}")
    return subprocess.run(cmd, cwd=PROJECT_DIRECTORY, check=False, capture_output=capture, text=True)


def env_python(env_dir: Path) -> Path:
    """Return the Python executable of a virtual, conda, or pixi environment."""
    if os.name == "nt":  # Windows: conda/pixi envs have python.exe at the root, venvs in Scripts/
        return env_dir / "python.exe" if (env_dir / "python.exe").exists() else env_dir / "Scripts" / "python.exe"
    return env_dir / "bin" / "python"


def find_executable() -> str | None:
    """Return the executable of the chosen package manager (for pip: the Python interpreter), if installed."""
    if PACKAGE_MANAGER == "conda":
        return os.environ.get("CONDA_EXE") or shutil.which("conda")
    if PACKAGE_MANAGER == "pip":
        if f"{sys.version_info.major}.{sys.version_info.minor}" == PYTHON_VERSION:
            return sys.executable
        return shutil.which(f"python{PYTHON_VERSION}")
    return shutil.which(PACKAGE_MANAGER)


def conda_executable() -> str:
    """Return the conda executable."""
    return os.environ.get("CONDA_EXE") or shutil.which("conda") or "conda"


def conda_env_prefixes() -> list[str]:
    """Return the paths of all existing conda environments."""
    try:
        return json.loads(run([conda_executable(), "env", "list", "--json"], capture=True).stdout)["envs"]
    except (json.JSONDecodeError, KeyError):
        return []


def new_conda_env_name() -> str:
    """Return a name for the new conda environment that is not taken yet."""
    base_name = f"{PROJECT_SLUG[:4]}_{PYTHON_VERSION[:4]}"
    taken = {Path(prefix).name for prefix in conda_env_prefixes()}
    name, counter = base_name, 0
    while name in taken:
        counter += 1
        name = f"{base_name}_{counter}"
    if counter:
        print(f"The conda environment '{base_name}' exists already. Using '{name}' instead ...")
    return name


def pip_install_project(python: Path) -> bool:
    """Install the project in editable mode together with its 'dev' dependency group (requires pip >= 25.1)."""
    return (
        run([str(python), "-m", "pip", "install", "--upgrade", "pip"]).returncode == 0
        and run([str(python), "-m", "pip", "install", "-e", ".", "--group", "dev"]).returncode == 0
    )


def setup_environment() -> tuple[Path | None, str]:
    """
    Set up the project environment with the chosen package manager.

    :return: Python executable of the environment (None if the setup failed or no package manager was chosen),
             and the name of the environment (used for the Jupyter kernel).
    """
    if PACKAGE_MANAGER == "none":
        return None, PROJECT_SLUG

    executable = find_executable()
    if executable is None:  # the user chose to continue without it in pre_gen_project.py
        print(f"{YELLOW}\n'{PACKAGE_MANAGER}' is not available, so the environment setup is skipped.\n{RESET}")
        return None, PROJECT_SLUG

    print(f"{BLUE}\nSetting up the project environment with {PACKAGE_MANAGER} ...\n{RESET}")
    python, name, success = None, PROJECT_SLUG, False

    if PACKAGE_MANAGER == "pixi":
        # Installs Python, the project (editable), and the 'dev' group as defined in [tool.pixi] of pyproject.toml
        python = env_python(PROJECT_DIRECTORY / ".pixi" / "envs" / "default")
        success = run([executable, "install"]).returncode == 0

    elif PACKAGE_MANAGER == "uv":
        # Pin the Python version in .python-version, then install the project (editable) & the 'dev' group
        python = env_python(PROJECT_DIRECTORY / ".venv")
        success = (
            run([executable, "python", "pin", PYTHON_VERSION]).returncode == 0
            and run([executable, "sync"]).returncode == 0
        )

    elif PACKAGE_MANAGER == "conda":
        name = new_conda_env_name()
        if run([executable, "create", "--name", name, f"python={PYTHON_VERSION}", "--yes"]).returncode == 0:
            prefix = next((p for p in conda_env_prefixes() if Path(p).name == name), None)
            if prefix:
                python = env_python(Path(prefix))
                success = pip_install_project(python)

    elif PACKAGE_MANAGER == "pip":
        python = env_python(PROJECT_DIRECTORY / ".venv")
        success = run([executable, "-m", "venv", ".venv"]).returncode == 0 and pip_install_project(python)

    if not success:
        print(
            f"{RED}\nSetting up the environment with {PACKAGE_MANAGER} failed (see output above).\n"
            f"Check the README.md on how to set up the environment manually.\n{RESET}"
        )
        return None, name
    return python, name


def register_jupyter_kernel(python: Path, name: str) -> None:
    """Register the project environment as Jupyter kernel."""
    print(f"{BLUE}\nAdding the environment as kernel '{name}' to Jupyter ...\n{RESET}")
    run([str(python), "-m", "ipykernel", "install", "--user", f"--name={name}"])


def notebook_step(name: str, ready: bool) -> tuple[str, ...]:
    """Return how to open the example notebook with the chosen notebook tool (text, commands)."""
    if NOTEBOOK == "jupyter":
        if ready:
            return (f"In Jupyter, select the kernel '{name}' to run notebooks in the project environment.",)
        return ("To use the project environment in Jupyter, register it as kernel (see code/README.md).",)
    return ("To open the example notebook with marimo, run:", f"{RUN_PREFIX}marimo edit {NOTEBOOK_FILES['marimo']}")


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


def write_manifest(stages: list[dict], note_sha: str | None) -> None:
    """
    Write the project file .scilaunch, which tags the example files for `scilaunch clean`.

    With `note_sha`, it also lists the note about the example files in README.md, which `scilaunch clean` removes
    once no example files are left.
    """
    lines = [
        MANIFEST_HEADER,
        "[template]",
        'name = "research-project (comprehensive)"',
        f"created = {toml_str(date.today().isoformat())}",
        "",
    ]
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


def git_init_and_commit(untracked: list[str]) -> None:
    """Initialize git (if needed) and make the first commit of the project, leaving the given files untracked."""
    if not (PROJECT_DIRECTORY / ".git").exists():
        print(f"{BLUE}\nActivating git in {PROJECT_SLUG} ...\n{RESET}")
        run(["git", "init", "--initial-branch=main"])
    print(f"{BLUE}\nRunning git add . & do first project commit (without the example files) ...\n{RESET}")
    run(["git", "add", "."])
    if untracked:
        run(["git", "rm", "--cached", "--quiet", "--ignore-unmatch", "--", *untracked], capture=True)
    run(["git", "commit", "-m", f"Initial commit of {PROJECT_SLUG}"])


def install_pre_commit_hook(python: Path | None) -> bool:
    """
    Install the git pre-commit hook (secret scanning with betterleaks).

    Use pre-commit from the project environment, or else pre-commit or prek on the PATH.

    :return: whether the hook was installed
    """
    if python is not None and run([str(python), "-m", "pre_commit", "--version"], capture=True).returncode == 0:
        cmd = [str(python), "-m", "pre_commit", "install"]
    elif tool := shutil.which("pre-commit") or shutil.which("prek"):
        cmd = [tool, "install"]
    else:
        return False  # the final hints explain how to install it
    print(f"{BLUE}\nInstalling git pre-commit hook for secret scanning ...\n{RESET}")
    return run(cmd).returncode == 0


def activation_step(name: str, ready: bool) -> tuple[str, ...]:
    """Return how to use the project environment, or how to set it up if this has not been done (text, commands)."""
    if not ready:
        if PACKAGE_MANAGER in {"pixi", "uv"}:
            setup = "pixi install" if PACKAGE_MANAGER == "pixi" else "uv sync"
            return (f"To set up the {PACKAGE_MANAGER} environment (see README.md), run:", setup)
        return ("Set up a Python environment for the project as described in README.md.",)
    venv_activate = r".venv\Scripts\activate" if os.name == "nt" else "source .venv/bin/activate"
    return {
        "pixi": ("To use the pixi environment, run:", "pixi shell  # or: pixi run <command>"),
        "uv": ("To use the uv environment, run:", f"{venv_activate}  # or: uv run <command>"),
        "conda": ("To activate the conda environment, run:", f"conda activate {name}"),
        "pip": ("To activate the virtual environment, run:", venv_activate),
    }[PACKAGE_MANAGER]


def caller_relative_path(path: Path) -> str:
    """Return the path relative to the directory scilaunch (or cookiecutter) was called from, if it lies within."""
    caller_dir = os.environ.get("PWD")  # working directory of the calling shell (this hook runs in the project folder)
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

    # Keep only the example notebook of the chosen notebook tool
    for tool, notebook_file in NOTEBOOK_FILES.items():
        if tool != NOTEBOOK:
            (PROJECT_DIRECTORY / notebook_file).unlink(missing_ok=True)

    # Remove all empty *_FILES
    print("\nRemoving empty placeholder files *_FILES from folders ...")
    for file_to_delete in Path(PROJECT_DIRECTORY).glob("**/*_FILES"):
        file_to_delete.unlink()

    # Add lines to .gitignore
    print("\nAdding project specific lines to .gitignore ...")
    with open(PROJECT_GITIGNORE, 'r+') as f:
        file_content = f.read()
        f.seek(0, 0)
        f.write(LINES_TO_ADD_TO_GITIGNORE + file_content)

    # Tag the example files (before anything else changes them)
    example_stages = collect_examples()
    write_manifest(example_stages, note_sha=examples_note_hash())

    # Set up the environment first, so that lock files are part of the first commit
    env_python_path, env_name = setup_environment()
    if env_python_path is not None and NOTEBOOK == "jupyter":
        register_jupyter_kernel(env_python_path, env_name)

    pre_commit_installed = True
    if INIT_GIT:
        git_init_and_commit(untracked=[file for stage in example_stages for file in stage["files"]])
        pre_commit_installed = install_pre_commit_hook(env_python_path)
    else:
        # Without git, there is no use for the pre-commit hook (secret scanning)
        (PROJECT_DIRECTORY / ".pre-commit-config.yaml").unlink(missing_ok=True)

    # Next steps (all commands are meant to be run in the project folder)
    env_ready = env_python_path is not None
    print(f"{GREEN}\n\nI am done creating the new research project in: {PROJECT_DIRECTORY}\n{RESET}")
    print_step("To enter your new project, run:", f"cd {caller_relative_path(PROJECT_DIRECTORY)}")
    print_step(*activation_step(env_name, ready=env_ready))
    if not pre_commit_installed:
        print_step(
            "To prevent secrets from leaking into the repository, activate the git pre-commit hook\n"
            "(pre-commit comes with the 'dev' dependency group of the environment):",
            f"{RUN_PREFIX}pre-commit install",
        )
    print_step(*notebook_step(env_name, ready=env_ready))
    print_step(
        "The template comes with example files (data, literature, code, etc.).\n"
        "After orientation, review and delete them by running:",
        "scilaunch clean",
    )

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
