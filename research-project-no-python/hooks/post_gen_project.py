#!/usr/bin/env python
"""
This hook is run after cookiecutter finishes creating the project.
We can't determine whether this runs before or after post_gen_project.sh script. This depends on the OS.
"""

# %% Import
import os
from pathlib import Path
import shlex
import shutil
import subprocess

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
PROJECT_DIRECTORY = Path.cwd().resolve()  # os.path.realpath(os.path.curdir)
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


def install_pre_commit_hook() -> bool:
    """
    Install the git pre-commit hook (secret scanning with betterleaks), if pre-commit or prek is available.

    :return: whether the hook was installed
    """
    tool = shutil.which("pre-commit") or shutil.which("prek")
    if tool is None:
        return False  # the final hints explain how to install it
    print("\033[34m\nInstalling git pre-commit hook for secret scanning ...\n\033[0m")
    return subprocess.run([tool, "install"], check=False).returncode == 0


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
            print(f"    \033[36m{command}\033[0m" + (f"  \033[90m# {comment}\033[0m" if comment else ""))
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
    with open(PROJECT_GITIGNORE, 'r+') as f:
        file_content = f.read()
        f.seek(0, 0)
        f.write(LINES_TO_ADD_TO_GITIGNORE + file_content)

    pre_commit_installed = True
    {% if cookiecutter.init_git -%}
    # Run git add . & make first commit
    if not (PROJECT_DIRECTORY / ".git/").exists():
        print("\033[34m\nActivating git in {{ cookiecutter.project_slug }} ...\n\033[0m")
        subprocess.run(["git", "init", "--initial-branch=main"], check=False)
    print("\033[34m\nRunning git add . & do first project commit ...\n\033[0m")
    subprocess.run(["git", "add", "."], check=False)
    subprocess.run(["git", "commit", "-m", "Initial commit of {{ cookiecutter.project_slug }}"], check=False)
    pre_commit_installed = install_pre_commit_hook()
    {% else %}
    # Remove .gitignore file
    # PROJECT_GITIGNORE.unlink()

    # Without git, there is no use for the pre-commit hook (secret scanning)
    (PROJECT_DIRECTORY / ".pre-commit-config.yaml").unlink(missing_ok=True)
    {% endif %}

    # Next steps (all commands are meant to be run in the project folder)
    print("\033[32m\n\nI am done creating the new research project in: %s\n\033[0m" % PROJECT_DIRECTORY)
    print_step("To enter your new project, run:", f"cd {caller_relative_path(PROJECT_DIRECTORY)}")
    if not pre_commit_installed:
        print_step(
            "To prevent secrets from leaking into the repository, install pre-commit and activate its git hook:",
            "pip install pre-commit",
            "pre-commit install",
        )

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
