#!/usr/bin/env python
"""
This hook is run before cookiecutter starts creating the project.

It checks the project slug and that the chosen package manager is installed (the code is in shared/hooks_common.py
of the template repository, which all template variants share).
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
from hooks_common import BLUE, RESET, check_package_manager, check_slug  # noqa: E402

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
# The slug can be typed by hand, so backslashes and quotes are escaped to keep this file valid Python
MODULE_NAME = "{{ cookiecutter.project_slug | replace('\\', '\\\\') | replace('"', '\\"') }}"
PACKAGE_MANAGER = "{{ cookiecutter.package_manager }}"
PYTHON_VERSION = "{{ cookiecutter.python_version }}"


# %% __main__  >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o

if __name__ == "__main__":
    # Check the slug first: it is the name of the project folder and the Python package
    check_slug(MODULE_NAME, "Python module name")
    check_package_manager(PACKAGE_MANAGER, PYTHON_VERSION)

    print(f"{BLUE}\n\nI am creating the research project: {MODULE_NAME}\n{RESET}")

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
