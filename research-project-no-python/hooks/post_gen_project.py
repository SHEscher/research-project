#!/usr/bin/env python
"""
This hook is run after cookiecutter finishes creating the project.

It cleans up the project folder (incl. .DS_Store files and __pycache__ folders copied from the template),
tags the example files in the project file .scilaunch (for `scilaunch clean`), or removes them if the user chose
a project without them (example_files), makes the first git commit (without the example files),
and installs the git pre-commit hook.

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
    collect_examples,
    git_init_and_commit,
    install_pre_commit_hook,
    note_hashes,
    print_step,
    remove_examples,
    remove_examples_note,
    remove_junk,
    remove_placeholder_files,
    write_examples_file,
    write_project_file,
)

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
PROJECT_SLUG = "{{ cookiecutter.project_slug }}"
INIT_GIT = {% if cookiecutter.init_git %}True{% else %}False{% endif %}
# Whether the project keeps the example files of the template (else the hook removes them)
EXAMPLE_FILES = {% if cookiecutter.example_files %}True{% else %}False{% endif %}
# Folder scilaunch was called from (empty with plain cookiecutter)
CALLER_DIR = "{{ cookiecutter._caller_dir | replace('\\', '\\\\') | replace('"', '\\"') }}"

# Name of this template variant in the project file .scilaunch
TEMPLATE_NAME = "research-project (no python)"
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
]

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

    pre_commit_installed, git_step = True, None
    if INIT_GIT:
        untracked = [file for stage in example_stages for file in stage["files"]]
        git_step = git_init_and_commit(PROJECT_SLUG, untracked, PRE_COMMIT_INSTALL)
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
    if example_stages:
        print_step(
            "The template comes with example files (data and literature).\n"
            "After orientation, review and delete them by running:",
            "scilaunch clean",
        )

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
