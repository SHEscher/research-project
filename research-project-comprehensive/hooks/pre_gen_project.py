#!/usr/bin/env python
"""This hook is run before cookiecutter starts creating the project."""

# %% Import
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
MODULE_REGEX = r"^[_a-zA-Z][_a-zA-Z0-9]+$"

# The slug can be typed by hand, so backslashes and quotes are escaped to keep this file valid Python
MODULE_NAME = "{{ cookiecutter.project_slug | replace('\\', '\\\\') | replace('"', '\\"') }}"
PACKAGE_MANAGER = "{{ cookiecutter.package_manager }}"
PYTHON_VERSION = "{{ cookiecutter.python_version }}"

INSTALL_HINTS = {
    "pixi": "Install pixi: https://pixi.sh",
    "uv": "Install uv: https://docs.astral.sh/uv/getting-started/installation/",
    "conda": "Install conda (e.g., miniforge): https://conda-forge.org/download/",
    "pip": (
        f"Install Python {PYTHON_VERSION}, so that `py -{PYTHON_VERSION}` (Windows) "
        f"or `python{PYTHON_VERSION}` (macOS, Linux) finds it."
    ),
}


# %% Functions >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o

def continue_without_environment() -> bool:
    """Ask whether to create the project without setting up its environment (no, if there is no terminal)."""
    if not sys.stdin.isatty():
        return False
    try:
        answer = input("Continue without setting up the environment? You can do this later (see README.md) [y/N]: ")
    except EOFError:
        return False
    return answer.strip().lower() in {"y", "yes"}


def find_python(version: str) -> str | None:
    """
    Return the path of a Python interpreter with the given version (e.g., '3.13'), or None if there is none.

    Keep in sync with find_python() in post_gen_project.py.
    """
    if f"{sys.version_info.major}.{sys.version_info.minor}" == version:
        return sys.executable
    candidates = [[python] for python in [shutil.which(f"python{version}")] if python]
    if os.name == "nt" and (launcher := shutil.which("py")):  # Windows has no pythonX.Y, but the py launcher
        candidates.append([launcher, f"-{version}"])
    for cmd in candidates:  # check that the candidate runs (e.g., a pyenv shim of an inactive version does not)
        try:
            result = subprocess.run(
                [*cmd, "-c", "import sys; print(sys.executable)"], capture_output=True, text=True, check=False
            )
        except OSError:
            continue
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    return None


def find_executable(package_manager: str) -> str | None:
    """Return the executable that the given package manager needs, or None if it is not installed."""
    if package_manager == "conda":
        return os.environ.get("CONDA_EXE") or shutil.which("conda")
    if package_manager == "pip":
        return find_python(PYTHON_VERSION)
    return shutil.which(package_manager)


# %% __main__  >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o

if __name__ == "__main__":
    # Check the slug first: it is the name of the project folder and the Python package
    if not re.match(MODULE_REGEX, MODULE_NAME):
        print(
            f"\033[31mERROR: The project slug ({MODULE_NAME}) is not a valid Python module name. "
            "Use only letters, digits and _ (no spaces or -), and do not start with a digit.\033[0m"
        )

        # Exit to cancel project
        sys.exit(1)

    if PACKAGE_MANAGER != "none" and find_executable(PACKAGE_MANAGER) is None:
        missing = f"The package manager '{PACKAGE_MANAGER}'"
        if PACKAGE_MANAGER == "pip":
            missing = f"Python {PYTHON_VERSION} (for pip)"
        print(
            f"\033[33m\n{missing} is not available on your machine.\n"
            f"{INSTALL_HINTS[PACKAGE_MANAGER]}\033[0m",
            flush=True,
        )
        if not continue_without_environment():
            print(
                "\033[31m\nAborted. Run again after the installation, or choose another package manager.\033[0m\n"
            )
            sys.exit(1)

    print(f"\033[34m\n\nI am creating the research project: {MODULE_NAME}\n\033[0m")

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
