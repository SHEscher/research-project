#!/usr/bin/env python
"""This hook is run before cookiecutter starts creating the project."""

# %% Import
import re
import sys

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
MODULE_REGEX = r"^[_a-zA-Z][_a-zA-Z0-9]+$"
# The slug can be typed by hand, so backslashes and quotes are escaped to keep this file valid Python
MODULE_NAME = "{{ cookiecutter.project_slug | replace('\\', '\\\\') | replace('"', '\\"') }}"


# %% __main__  >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o

if __name__ == "__main__":
    if not re.match(MODULE_REGEX, MODULE_NAME):
        print(
            f"\033[31mERROR: The project slug ({MODULE_NAME}) is not a valid name. "
            "Use only letters, digits and _ (no spaces or -), and do not start with a digit.\033[0m"
        )

        # Exit to cancel project
        sys.exit(1)

    print(f"\033[34m\n\nI am creating the research project: {MODULE_NAME}\n\033[0m")

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
