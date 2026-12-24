#!/usr/bin/env python
"""
This hook is run after cookiecutter finishes creating the project.

It cleans up the project folder (incl. .DS_Store files and __pycache__ folders copied from the template),
makes the first git commit, and installs the git pre-commit hook.

The code that all template variants share is in shared/hooks_common.py of the template repository.
"""

# %% Import
from __future__ import annotations

import os
import sys
from pathlib import Path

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
    GREEN,
    PROJECT_DIRECTORY,
    RESET,
    add_protection_rules,
    caller_relative_path,
    git_init_and_commit,
    install_pre_commit_hook,
    print_step,
    remove_junk,
    remove_placeholder_files,
    write_project_file,
)

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
PROJECT_SLUG = "{{ cookiecutter.project_slug }}"
TEMPLATE_NAME = "research-project (lite)"  # for the project file .scilaunch
INIT_GIT = {% if cookiecutter.init_git %}True{% else %}False{% endif %}
# Folder scilaunch was called from (empty with plain cookiecutter)
CALLER_DIR = "{{ cookiecutter._caller_dir | replace('\\', '\\\\') | replace('"', '\\"') }}"

# Command to install the git pre-commit hook, in the steps to finish the git setup by hand
PRE_COMMIT_INSTALL = "pre-commit install  # (needs pre-commit: pip install pre-commit)"


# %% __main__  >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o

if __name__ == "__main__":
    # Remove .DS_Store files and __pycache__ folders that cookiecutter copied from the template
    remove_junk()

    # Remove license file if not open source
    if "I will add one later" in "{{ cookiecutter.open_source_license }}":
        (PROJECT_DIRECTORY / "LICENSE").unlink()

    # Remove all empty *_FILES
    remove_placeholder_files()

    # Put the protection rules on top of .gitignore
    add_protection_rules()

    # Write .scilaunch: the template and its version (committed with the project; lite has no example files)
    write_project_file(TEMPLATE_NAME, TEMPLATE_DIR)

    pre_commit_installed, git_step = True, None
    if INIT_GIT:
        git_step = git_init_and_commit(PROJECT_SLUG, [], PRE_COMMIT_INSTALL)
        if git_step is None:
            pre_commit_installed = install_pre_commit_hook()
    # Without git, .gitignore and .pre-commit-config.yaml stay: they protect data and secrets once git is set up later

    # Next steps (all commands are meant to be run in the project folder)
    print(f"{GREEN}\n\nI am done creating the new research project in: {PROJECT_DIRECTORY}\n{RESET}")
    print_step("To enter your new project, run:", f"cd {caller_relative_path(PROJECT_DIRECTORY, CALLER_DIR)}")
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
    )

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
