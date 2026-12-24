#!/usr/bin/env python
"""
This hook is run after cookiecutter finishes creating the project.

It cleans up the project folder (incl. .DS_Store files and __pycache__ folders copied from the template),
tags the template's example files in the project file .scilaunch (kept out of git, like the example files),
or removes them if the user chose a project without them (example_files),
sets up the project environment with the chosen package manager (and a Jupyter kernel, if Jupyter is the chosen
notebook tool), makes the first git commit
(incl. lock files, without the example files), and installs the git pre-commit hook.

The code that all template variants share is in shared/hooks_common.py of the template repository.
"""

# %% Import
from __future__ import annotations

import json
import os
import shutil
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

# The hooks of all template variants share their code: shared/hooks_common.py in the template repository, next to
# the folder of this variant (cookiecutter's _repo_dir). This hook runs from a temporary file in the project folder,
# so a relative _repo_dir (a relative template path given to cookiecutter) is taken from the calling shell's folder.
TEMPLATE_DIR = Path(os.environ.get("PWD", ""), {{ cookiecutter.get("_repo_dir", "") | tojson }})
SHARED_DIR = TEMPLATE_DIR.parent / "shared"
if not (SHARED_DIR / "hooks_common.py").is_file():
    print(
        f"\033[31mERROR: The shared hook code ({SHARED_DIR / 'hooks_common.py'}) is missing. A template variant "
        "does not work on its own: use the whole research-project template (with its folder shared/).\033[0m"
    )
    sys.exit(1)
sys.dont_write_bytecode = True  # keep the template folder free of __pycache__
sys.path.insert(0, str(SHARED_DIR))
from hooks_common import (  # noqa: E402
    BLUE,
    GREEN,
    PROJECT_DIRECTORY,
    RED,
    RESET,
    YELLOW,
    add_protection_rules,
    caller_relative_path,
    collect_examples,
    find_executable,
    git_init_and_commit,
    install_pre_commit_hook,
    manual_git_commands,
    note_hashes,
    print_step,
    remove_examples,
    remove_examples_note,
    remove_junk,
    remove_placeholder_files,
    run,
    write_examples_file,
    write_project_file,
)

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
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
# Whether the project keeps the example files of the template (else the hook removes them)
EXAMPLE_FILES = {% if cookiecutter.example_files %}True{% else %}False{% endif %}
# Folder scilaunch was called from (empty with plain cookiecutter)
CALLER_DIR = "{{ cookiecutter._caller_dir | replace('\\', '\\\\') | replace('"', '\\"') }}"

# Name of this template variant in the project file .scilaunch
TEMPLATE_NAME = "research-project (comprehensive)"
# Example files of the template: listed (with hashes) in the project file .scilaunch, left out of the first commit,
# and removable in stages with `scilaunch clean` (glob patterns relative to the project root)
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

# Prefix to run a command in the project environment without activating it
RUN_PREFIX = {"pixi": "pixi run ", "uv": "uv run "}.get(PACKAGE_MANAGER, "")
PRE_COMMIT_INSTALL = f"{RUN_PREFIX}pre-commit install"
# Steps after the environment setup that failed with an unexpected error (see guarded())
FAILED_STEPS: list[str] = []


# %% Functions >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o


def env_python(env_dir: Path) -> Path:
    """Return the Python executable of a virtual, conda, or pixi environment."""
    if os.name == "nt":  # Windows: conda/pixi envs have python.exe at the root, venvs in Scripts/
        return env_dir / "python.exe" if (env_dir / "python.exe").exists() else env_dir / "Scripts" / "python.exe"
    return env_dir / "bin" / "python"


def conda_executable() -> str:
    """Return the path of the conda executable, or plain 'conda' if it cannot be found."""
    return os.environ.get("CONDA_EXE") or shutil.which("conda") or "conda"


def conda_env_prefixes() -> list[str]:
    """Return the paths of all existing conda environments (empty if conda does not answer with valid JSON)."""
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

    executable = find_executable(PACKAGE_MANAGER, PYTHON_VERSION)
    if executable is None:  # the user chose to continue without it in pre_gen_project.py
        missing = f"Python {PYTHON_VERSION}" if PACKAGE_MANAGER == "pip" else f"'{PACKAGE_MANAGER}'"
        print(f"{YELLOW}\n{missing} is not available, so the environment setup is skipped.\n{RESET}")
        return None, PROJECT_SLUG

    print(f"{BLUE}\nSetting up the project environment with {PACKAGE_MANAGER} ...\n{RESET}")
    python, name, success = None, PROJECT_SLUG, False
    conda_env_created = False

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
        conda_env_created = (
            run([executable, "create", "--name", name, f"python={PYTHON_VERSION}", "--yes"]).returncode == 0
        )
        if conda_env_created:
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
            f"Check the README.md on how to set up the environment manually.{RESET}"
        )
        if PACKAGE_MANAGER == "conda" and conda_env_created:
            print(
                f"{RED}The conda environment '{name}' exists already, remove it with: "
                f"conda env remove --name {name}{RESET}"
            )
        print()
        return None, name
    return python, name


def register_jupyter_kernel(python: Path, name: str) -> bool:
    """Register the project environment as Jupyter kernel, and return whether this worked."""
    print(f"{BLUE}\nAdding the environment as kernel '{name}' to Jupyter ...\n{RESET}")
    if run([str(python), "-m", "ipykernel", "install", "--user", f"--name={name}"]).returncode == 0:
        return True
    print(f"{RED}\nRegistering the Jupyter kernel failed (see output above).\n{RESET}")
    return False


def notebook_step(env_name: str, env_ready: bool) -> tuple[str, ...]:
    """
    Return how to open the example notebook with the chosen notebook tool.

    :param env_name: name of the environment, which is also the name of the Jupyter kernel
    :param env_ready: whether the environment was set up (and, for Jupyter, registered as kernel)
    :return: the text of the step, followed by the shell commands for it
    """
    if NOTEBOOK == "jupyter":
        if env_ready:
            return (f"In Jupyter, select the kernel '{env_name}' to run notebooks in the project environment.",)
        return ("To use the project environment in Jupyter, register it as kernel (see code/README.md).",)
    return ("To open the example notebook with marimo, run:", f"{RUN_PREFIX}marimo edit {NOTEBOOK_FILES['marimo']}")


def activation_step(env_name: str, env_ready: bool) -> tuple[str, ...]:
    """Return how to use the project environment, or how to set it up if this has not been done (text, commands)."""
    if not env_ready:
        if PACKAGE_MANAGER in {"pixi", "uv"}:
            setup = "pixi install" if PACKAGE_MANAGER == "pixi" else "uv sync"
            return (f"To set up the {PACKAGE_MANAGER} environment (see README.md), run:", setup)
        return ("Set up a Python environment for the project as described in README.md.",)
    venv_activate = r".venv\Scripts\activate" if os.name == "nt" else "source .venv/bin/activate"
    return {
        "pixi": ("To use the pixi environment, run:", "pixi shell  # or: pixi run <command>"),
        "uv": ("To use the uv environment, run:", f"{venv_activate}  # or: uv run <command>"),
        "conda": ("To activate the conda environment, run:", f"conda activate {env_name}"),
        "pip": ("To activate the virtual environment, run:", venv_activate),
    }[PACKAGE_MANAGER]


def print_next_steps(
    env_name: str,
    env_ready: bool,
    notebook_ready: bool,
    git_step: tuple[str, ...] | None,
    pre_commit_installed: bool,
    has_examples: bool,
) -> None:
    """
    Print the next steps for the user (all commands are meant to be run in the project folder).

    :param env_name: name of the environment, which is also the name of the Jupyter kernel
    :param env_ready: whether the environment was set up
    :param notebook_ready: whether the notebook tool can use the environment
    :param git_step: how to finish the git setup by hand (None if git is done)
    :param pre_commit_installed: whether the git pre-commit hook is installed
    :param has_examples: whether the project has example files (to review and delete with `scilaunch clean`)
    """
    print(f"{GREEN}\n\nI am done creating the new research project in: {PROJECT_DIRECTORY}\n{RESET}")
    print_step("To enter your new project, run:", f"cd {caller_relative_path(PROJECT_DIRECTORY, CALLER_DIR)}")
    print_step(*activation_step(env_name, env_ready=env_ready))
    if git_step is not None:
        print_step(*git_step)
    if not pre_commit_installed:
        print_step(
            "To prevent secrets from leaking into the repository, activate the git pre-commit hook\n"
            "(pre-commit comes with the 'dev' dependency group of the environment):",
            PRE_COMMIT_INSTALL,
        )
    print_step(*notebook_step(env_name, env_ready=notebook_ready))
    print_step(
        "Some project files contain TODOs for you (e.g., the keywords in pyproject.toml),\n"
        "and the READMEs have sections for you to fill in. To list them, run:",
        "scilaunch todo",
    )
    if has_examples:
        print_step(
            "The template comes with example files (data, literature, code, etc.).\n"
            "After orientation, review and delete them by running:",
            "scilaunch clean",
        )


def guarded(step: str, func: Callable, *args: Any, fallback: Any = None) -> Any:
    """
    Run a step after the environment setup, and report an unexpected error instead of raising it.

    A failing hook makes cookiecutter delete the project folder, but the environment and the Jupyter kernel
    (outside the project folder) would stay behind.

    :return: the result of the step, or the fallback if the step raised an error
    """
    try:
        return func(*args)
    except Exception as error:  # noqa: BLE001
        FAILED_STEPS.append(step)
        print(f"{RED}\n{step} failed unexpectedly: {error!r}\n{RESET}")
        return fallback


def print_failed_steps(env_name: str, env_ready: bool, kernel_registered: bool) -> None:
    """Print which steps failed unexpectedly, and how to start over (incl. removing environment & kernel)."""
    removal = []
    if PACKAGE_MANAGER == "conda" and env_ready:
        removal.append(f"conda env remove --name {env_name}")
    if kernel_registered:
        removal.append(f"jupyter kernelspec uninstall {env_name}")
    text = (
        f"{RED}These steps failed unexpectedly: {', '.join(FAILED_STEPS)} (see the errors above).\n"
        "Finish them by hand (see README.md), or start over: delete the project folder"
    )
    if removal:
        text += ", and remove what was created outside of it:"
    print_step(text + RESET, *removal)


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
    remove_placeholder_files()

    # Put the protection rules on top of .gitignore
    add_protection_rules()

    # Find the example files (before anything else changes them), and remove them if the user does not want them
    example_stages = collect_examples(EXAMPLE_STAGES)
    if not EXAMPLE_FILES:
        remove_examples(example_stages)
        remove_examples_note()
        example_stages = []

    # Write .scilaunch (the template, committed) and .scilaunch.examples (the example files with hashes, and the notes
    # about them in README.md and the BibTeX file, for `scilaunch clean`; ignored by git)
    write_project_file(TEMPLATE_NAME, TEMPLATE_DIR)
    write_examples_file(example_stages, note_hashes(["README.md", f"literature/{PROJECT_SLUG}.bib"]))

    # Set up the environment first, so that lock files are part of the first commit
    env_python_path, env_name = setup_environment()
    env_ready = env_python_path is not None

    # From here on, errors must not abort the hook: cookiecutter would delete the project folder, but leave the
    # environment and the Jupyter kernel behind. guarded() reports them instead.
    kernel_registered = False
    if env_ready and NOTEBOOK == "jupyter":
        kernel_registered = guarded(
            "Registering the Jupyter kernel", register_jupyter_kernel, env_python_path, env_name, fallback=False
        )

    pre_commit_installed, git_step = True, None
    if INIT_GIT:
        untracked = [file for stage in example_stages for file in stage["files"]]
        git_step = guarded(
            "The git setup",
            git_init_and_commit,
            PROJECT_SLUG,
            untracked,
            PRE_COMMIT_INSTALL,
            fallback=(
                "To set up git by hand, run:",
                *manual_git_commands(PROJECT_SLUG, untracked, PRE_COMMIT_INSTALL),
            ),
        )
        if git_step is None:
            pre_commit_installed = guarded(
                "Installing the pre-commit hook", install_pre_commit_hook, env_python_path, fallback=False
            )
    # Without git, .gitignore and .pre-commit-config.yaml stay: they protect data and secrets once git is set up later

    # Next steps (all commands are meant to be run in the project folder)
    guarded(
        "Printing the next steps",
        print_next_steps,
        env_name,
        env_ready,
        env_ready and (NOTEBOOK != "jupyter" or kernel_registered),
        git_step,
        pre_commit_installed,
        bool(example_stages),
    )
    if FAILED_STEPS:
        print_failed_steps(env_name, env_ready=env_ready, kernel_registered=kernel_registered)

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
