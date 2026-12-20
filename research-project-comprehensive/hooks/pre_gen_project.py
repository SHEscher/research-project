#!/usr/bin/env python
"""This hook is run before cookiecutter starts creating the project."""

# %% Import
from __future__ import annotations

import os
import re
import shutil
import sys


# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
MODULE_REGEX = r'^[_a-zA-Z][_a-zA-Z0-9]+$'

MODULE_NAME = '{{ cookiecutter.project_slug }}'
PACKAGE_MANAGER = '{{ cookiecutter.package_manager }}'
PYTHON_VERSION = '{{ cookiecutter.python_version }}'
NOTEBOOK = '{{ cookiecutter.notebook }}'
MARIMO_MIN_PYTHON = (3, 11)

INSTALL_HINTS = {
    "pixi": "Install pixi: https://pixi.sh",
    "uv": "Install uv: https://docs.astral.sh/uv/getting-started/installation/",
    "conda": "Install conda (e.g., miniforge): https://conda-forge.org/download/",
    "pip": f"Install Python {PYTHON_VERSION} so that `python{PYTHON_VERSION}` is on your PATH.",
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


def find_executable(package_manager: str) -> str | None:
    """Return the executable that the given package manager needs, or None if it is not installed."""
    if package_manager == "conda":
        return os.environ.get("CONDA_EXE") or shutil.which("conda")
    if package_manager == "pip":
        if f"{sys.version_info.major}.{sys.version_info.minor}" == PYTHON_VERSION:
            return sys.executable
        return shutil.which(f"python{PYTHON_VERSION}")
    return shutil.which(package_manager)


def python_version_tuple(version: str) -> tuple[int, ...]:
    """Return the major and minor part of a version string as tuple of ints, e.g., '3.13' -> (3, 13)."""
    try:
        return tuple(int(part) for part in version.split(".")[:2])
    except ValueError:
        return ()


# %% __main__  >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o

if __name__ == '__main__':

    if NOTEBOOK == "marimo" and python_version_tuple(PYTHON_VERSION) < MARIMO_MIN_PYTHON:
        print(
            f"\033[31m\nmarimo requires Python >= 3.11 (chosen: {PYTHON_VERSION}).\n"
            "Choose a newer Python version, or Jupyter as notebook tool.\033[0m\n"
        )
        sys.exit(1)

    if PACKAGE_MANAGER != "none" and find_executable(PACKAGE_MANAGER) is None:
        print(
            f"\033[33m\nThe package manager '{PACKAGE_MANAGER}' is not available on your machine.\n"
            f"{INSTALL_HINTS[PACKAGE_MANAGER]}\033[0m",
            flush=True,
        )
        if not continue_without_environment():
            print(
                "\033[31m\nAborted. Run again after the installation, or choose another package manager.\033[0m\n"
            )
            sys.exit(1)

    if not re.match(MODULE_REGEX, MODULE_NAME):

        print("\033[31mERROR: The project slug (%s) is not a valid Python module name. "
              "Please do not use a - and use _ instead\033[0m" % MODULE_NAME)

        # Exit to cancel project
        sys.exit(1)

    print("\033[34m\n\nI am creating the research project: %s\n\033[0m" % MODULE_NAME)

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
