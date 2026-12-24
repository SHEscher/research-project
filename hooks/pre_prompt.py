"""
Check before any question if cookiecutter >= 2.5.0 is installed, and if scilaunch (if used) is new enough.

The template can also be used with plain cookiecutter (no scilaunch installed): then the scilaunch check is skipped.
"""

# %% Import
import sys
from importlib.metadata import PackageNotFoundError, version

from cookiecutter import __version__ as cookiecutter_version

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
# Raise this together with `TEMPLATE_API` in scilaunch's `__init__.py` whenever the template starts to rely on a new
# scilaunch feature. scilaunch <= 0.3.1 has no `TEMPLATE_API` and counts as 1.
TEMPLATE_API = 3


# %% Functions >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o


def check_scilaunch() -> None:
    """Stop if scilaunch is too old for this template (cookiecutter runs hooks with the caller's Python)."""
    try:
        import scilaunch
    except ImportError:
        return  # plain cookiecutter
    if getattr(scilaunch, "TEMPLATE_API", 1) >= TEMPLATE_API:
        return
    try:
        scilaunch_version = version("scilaunch")
    except PackageNotFoundError:
        scilaunch_version = getattr(scilaunch, "__version__", "unknown")
    print(f"\nscilaunch == {scilaunch_version} is installed, but this version of the research-project template")
    print("needs a newer scilaunch. Update scilaunch, then rerun the command:\n")
    print("    uv tool upgrade scilaunch  # if installed with uv")
    print("    pip install -U scilaunch   # if installed with pip")
    print("\033[31m\nERROR: scilaunch is too old for this template.\n\033[0m")
    sys.exit(1)


# %% __main__  >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
if __name__ == "__main__":
    if tuple(map(int, cookiecutter_version.split("."))) < tuple(map(int, "2.5.0".split("."))):
        print(f"\ncookiecutter == {cookiecutter_version} is installed.")
        print("\033[31mERROR: You need to update cookiecutter to >= 2.5.0. Then rerun the command.\n\033[0m")
        sys.exit(1)
    check_scilaunch()

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
