#!/usr/bin/env python
"""
This hook is run after cookiecutter finishes creating the project.

It cleans up the project folder, tags the template's example files in the project file .scilaunch,
sets up the project environment with the chosen package manager (and a Jupyter kernel, if Jupyter is the chosen
notebook tool), makes the first git commit
(incl. lock files, without the example files), and installs the git pre-commit hook (secret scanning).
"""

# %% Import
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
PROJECT_DIRECTORY = Path.cwd().resolve()
PROJECT_GITIGNORE = PROJECT_DIRECTORY / ".gitignore"
LINES_TO_ADD_TO_GITIGNORE = """# Bigger research folders
data/
literature/pdfs/
organization/
publications/
results/

# Private configs in ./code/configs/
*_config.toml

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


def notebook_hint(name: str, ready: bool) -> str:
    """Return how to open the example notebook with the chosen notebook tool."""
    if NOTEBOOK == "jupyter":
        if ready:
            return f"In Jupyter, select the kernel '{name}' to run notebooks in the project environment."
        return "To use the project environment in Jupyter, register it as kernel (see code/README.md)."
    prefix = {"pixi": "pixi run ", "uv": "uv run "}.get(PACKAGE_MANAGER, "")
    return f"To open the example notebook with marimo, run:\n\n{prefix}marimo edit {NOTEBOOK_FILES['marimo']}"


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


def write_manifest(stages: list[dict]) -> None:
    """Write the project file .scilaunch, which tags the example files for `scilaunch clean`."""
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


def install_pre_commit_hook(python: Path | None) -> None:
    """
    Install the git pre-commit hook (secret scanning with betterleaks).

    Use pre-commit from the project environment, or else pre-commit or prek on the PATH.
    """
    if python is not None and run([str(python), "-m", "pre_commit", "--version"], capture=True).returncode == 0:
        cmd = [str(python), "-m", "pre_commit", "install"]
    elif tool := shutil.which("pre-commit") or shutil.which("prek"):
        cmd = [tool, "install"]
    else:
        print(
            f"{YELLOW}\nTo prevent secrets from leaking into the repository, install pre-commit (e.g., `pip install pre-commit`) "
            f"and run `pre-commit install` in the project root.\n{RESET}"
        )
        return
    print(f"{BLUE}\nInstalling git pre-commit hook for secret scanning ...\n{RESET}")
    run(cmd)


def activation_hint(name: str, ready: bool) -> str:
    """Return how to use the project environment, or how to set it up if this has not been done (ready=False)."""
    if not ready:
        setup = {"pixi": " (pixi install)", "uv": " (uv sync)"}.get(PACKAGE_MANAGER, "")
        return f"Set up a Python environment for the project as described in README.md{setup}"
    venv_activate = r".venv\Scripts\activate" if os.name == "nt" else "source .venv/bin/activate"
    return {
        "pixi": "To use the pixi environment, run:\n\npixi shell  # or: pixi run <command>",
        "uv": f"To use the uv environment, run:\n\n{venv_activate}  # or: uv run <command>",
        "conda": f"To activate the conda environment, run:\n\nconda activate {name}",
        "pip": f"To activate the virtual environment, run:\n\n{venv_activate}",
    }.get(PACKAGE_MANAGER, "Set up a Python environment for the project as described in README.md")


# %% __main__  >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o

if __name__ == "__main__":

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
    write_manifest(example_stages)

    # Set up the environment first, so that lock files are part of the first commit
    env_python_path, env_name = setup_environment()
    if env_python_path is not None and NOTEBOOK == "jupyter":
        register_jupyter_kernel(env_python_path, env_name)

    if INIT_GIT:
        git_init_and_commit(untracked=[file for stage in example_stages for file in stage["files"]])
        install_pre_commit_hook(env_python_path)
    else:
        # Without git, there is no use for the pre-commit hook (secret scanning)
        (PROJECT_DIRECTORY / ".pre-commit-config.yaml").unlink(missing_ok=True)

    print(f"{GREEN}\n\nI am done creating the new research project in: {PROJECT_DIRECTORY}\n{RESET}")
    print(
        f"{YELLOW}The template comes with example files (data, literature, code, etc.).\n"
        f"After orientation, review and delete them by running: scilaunch clean\n{RESET}"
    )
    print(f"\n{activation_hint(env_name, ready=env_python_path is not None)}\n")
    print(f"{notebook_hint(env_name, ready=env_python_path is not None)}\n")

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
