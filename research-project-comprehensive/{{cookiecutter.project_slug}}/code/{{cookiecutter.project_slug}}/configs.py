"""
Configurations for the {{ cookiecutter.project_name | replace("\\", "\\\\") | replace('"', '\\"') }} project.

Note:
----
    * store private configs (e.g., passwords, API keys) next to 'config.toml' in files named "_*.toml",
      e.g., "code/configs/_config.toml" (see "private_config.example.toml"), which are ignored by git
    * 'config.toml' is loaded first, then the private files in sorted order; their values update (deep-merge)
      the values of 'config.toml'
    * the project root is the folder two levels above this file (code/{{ cookiecutter.project_slug }}/configs.py),
      unless 'paths.PROJECT_ROOT' is set in a config file (as an absolute path)
    * all relative paths in [paths] become absolute paths (relative to the project root)
    * the project root becomes the working directory, unless 'SET_WORKING_DIR = false' is set in a config file

Alternatives:
-----------
    * load *configs.toml's with tomllib (see below) and process it further with the package python-box
    * configs could also be set using an .env file together with the python-dotenv package.

Author: Simon M. Hofmann
GitHub: SHEscher
Years: 2023


"""

# %% Imports
from __future__ import annotations

import logging.config
import os
import tomllib
from pathlib import Path
from typing import Any

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o

# Folder of the config files: code/configs/ (this file is in code/{{ cookiecutter.project_slug }}/)
CONFIG_DIR = Path(__file__).resolve().parents[1] / "configs"
PUBLIC_CONFIG = "config.toml"  # shared config file (tracked by git)
PRIVATE_CONFIG_PATTERN = "_*.toml"  # private config files (ignored by git), e.g., "_config.toml"

# %% Config class & functions ><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o


def _iter_nested_dicts(nested_dict: dict[str, Any]) -> Any:
    """Yield all values of the nested dicts (the dicts themselves are not yielded)."""
    for value in nested_dict.values():
        if isinstance(value, dict):
            yield from _iter_nested_dicts(value)
        else:
            yield value


def _create_parent_dirs(config_as_dict: dict[str, Any]) -> None:
    """Create the parent folders of all log files named in the given dict."""
    for value in _iter_nested_dicts(config_as_dict):
        if isinstance(value, str) and value.endswith(".log"):
            Path(PROJECT_ROOT, value).parent.mkdir(parents=True, exist_ok=True)


def _read_toml(path: Path) -> dict[str, Any]:
    """Read a TOML file from disk into a dict."""
    with path.open("rb") as f:
        return tomllib.load(f)


def _deep_merge(base: dict[str, Any], new: dict[str, Any]) -> dict[str, Any]:
    """Merge nested dicts recursively: values of `new` update the values of `base` (returns a new dict)."""
    merged = dict(base)
    for key, value in new.items():
        if isinstance(merged.get(key), dict) and isinstance(value, dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _config_files(config_dir: str | Path) -> list[Path]:
    """Return the config files in the order they are loaded: 'config.toml', then the private files (sorted)."""
    config_dir = Path(config_dir)
    public_config = config_dir / PUBLIC_CONFIG
    if not public_config.is_file():
        msg = (
            f"Config file '{public_config}' not found. Is the project installed in editable mode "
            "(e.g., `uv sync` or `pip install -e .`)?"
        )
        raise FileNotFoundError(msg)
    return [public_config, *sorted(config_dir.glob(PRIVATE_CONFIG_PATTERN))]


def _load_configs(config_dir: str | Path) -> dict[str, Any]:
    """Load and deep-merge all config files in the given folder (see _config_files() for the order)."""
    merged: dict[str, Any] = {}
    for config_file in _config_files(config_dir):
        merged = _deep_merge(merged, _read_toml(config_file))
    return merged


class _CONFIG:
    """Configuration object."""

    def __init__(self, config_dict: dict | None = None):
        """Create the config object, and load the given entries into it (see update())."""
        if config_dict is not None:
            self.update(config_dict)

    def __getattr__(self, name: str):
        """Raise an AttributeError that explains where to set a missing config entry."""
        # Only called if the attribute is not found the usual way
        if name.startswith("_"):  # internals (e.g., of copy, pickle, IPython): plain error
            raise AttributeError(name)
        msg = (
            f"No config entry '{name}'. Set it in 'code/configs/{PUBLIC_CONFIG}', or, if it is private "
            "(e.g., a password or API key), in 'code/configs/_config.toml' (see 'private_config.example.toml')."
        )
        raise AttributeError(msg)

    def __repr__(self):
        """Implement __repr__ of _CONFIG."""
        str_out = "_CONFIG("
        list_attr = [k for k in self.__dict__ if not k.startswith("_")]
        ctn = 0  # counter for visible attributes only
        for key, val in self.__dict__.items():
            if key.startswith("_"):
                # ignore hidden attributes
                continue
            ctn += 1
            str_out += f"{key}="
            if isinstance(val, _CONFIG):
                str_out += val.__str__()
            else:
                str_out += f"'{val}'" if isinstance(val, str) else f"{val}"

            str_out += ", " if ctn < len(list_attr) else ""
        return str_out + ")"

    def update(self, new_configs: dict[str, Any]):
        """Add entries from a dict: nested dicts become _CONFIG objects, as do dicts inside lists and tuples."""
        for k, val in new_configs.items():
            if isinstance(val, (list, tuple)):
                setattr(self, k, [_CONFIG(x) if isinstance(x, dict) else x for x in val])
            else:
                setattr(self, k, _CONFIG(val) if isinstance(val, dict) else val)

    def show(self, indent: int = 0):
        """
        Display the nested configuration information.

        :param indent: The number of tabs to use for indentation (default: 0)
        :type indent: int
        :return: None
        """
        for key, val in self.__dict__.items():
            if isinstance(val, _CONFIG):
                print("\t" * indent + f"{key}:")
                val.show(indent=indent + 1)
            else:
                _val = val.replace("\n", "\\n").replace("\t", "\\t") if isinstance(val, str) else val
                print("\t" * indent + f"{key}: " + (f"'{_val}'" if isinstance(val, str) else f"{val}"))

    def asdict(self):
        """Return the entries as a nested dict (lists are returned as they are, not converted entry by entry)."""
        dict_out = {}
        for key, val in self.__dict__.items():
            if isinstance(val, _CONFIG):
                dict_out.update({key: val.asdict()})
            else:
                dict_out.update({key: val})
        return dict_out

    def update_paths(self, parent_path: str | None = None, for_logging: bool = False):
        """Update relative paths to PROJECT_ROOT dir."""
        # Use the project root dir as the parent path if not specified
        parent_path = self.PROJECT_ROOT if hasattr(self, "PROJECT_ROOT") else parent_path

        if parent_path is not None:
            parent_path = str(Path(parent_path).absolute())

            for key, path in self.__dict__.items():
                if isinstance(path, str) and not Path(path).is_absolute():
                    if for_logging and key != "filename":
                        # In the case of logging configs, apply only on filename
                        continue
                    self.__dict__.update({key: str(Path(parent_path).joinpath(path))})

                elif isinstance(path, _CONFIG):
                    path.update_paths(parent_path=parent_path, for_logging=for_logging)

        else:
            print("\033[91mPaths can't be converted to absolute paths, since no PROJECT_ROOT is found!\033[0m")  # red


def _set_wd(new_dir: str | Path) -> None:
    """
    Set the given directory as the new working directory of the project.

    :param new_dir: name of new working directory (must be in the project folder)
    """
    print("\033[94m" + f"Current working dir:\t{Path.cwd()}" + "\033[0m")  # print blue

    # Check if new_dir is a folder path or just a folder name
    new_dir = Path(new_dir)
    if new_dir.is_absolute():
        found = new_dir.is_dir()
        change_dir = new_dir.absolute() != Path.cwd()
        if found and change_dir:
            os.chdir(new_dir)

    else:
        # Remove '/' if new_dir == 'folder/' OR '/folder'
        new_dir = new_dir.name

        # Check if new_dir is the current dir
        found = new_dir == Path.cwd().name
        change_dir = not found

        # First look down the tree
        if not found:
            # Note: This works only for unique folder names
            paths_found = sorted(Path(PROJECT_ROOT).parent.glob(f"**/{new_dir}"), key=lambda x: len(x.parents))
            if len(paths_found) > 1:
                msg = (
                    f"Found multiple folders with name '{new_dir}' in project '{PROJECT_NAME}'!\n\n"
                    f"Please specify the absolute path to the desired folder:\n\n{[str(p) for p in paths_found]}"
                )
                raise ValueError(msg)

            if len(paths_found) == 1:
                found = True
                os.chdir(paths_found.pop())

    if found and change_dir:
        print("\033[93m" + f"New working dir: '{Path.cwd()}'\n" + "\033[0m")  # yellow print
    elif found and not change_dir:
        pass
    else:
        print("\033[91m" + f"Given folder not found. Working dir remains: '{Path.cwd()}'\n" + "\033[0m")  # red print


# %% Setup configuration object < o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o

# Instantiate config object
config = _CONFIG()  # ready for import in other scripts

# Load config files: 'config.toml' first, then the private files '_*.toml' (sorted), deep-merged
config.update(new_configs=_load_configs(CONFIG_DIR))

# Extract some useful globals
PROJECT_NAME = config.PROJECT_NAME  # ready for import in other scripts

# Get the project root path
if hasattr(config.paths, "PROJECT_ROOT"):
    PROJECT_ROOT = config.paths.PROJECT_ROOT  # ready for import in other scripts
else:
    # The project root is two levels above this file: PROJECT_ROOT/code/{{ cookiecutter.project_slug }}/configs.py
    PROJECT_ROOT = str(Path(__file__).resolve().parents[2])
    config.paths.PROJECT_ROOT = PROJECT_ROOT
# Make the relative paths absolute (relative to PROJECT_ROOT), so they do not depend on the working directory
config.paths.update_paths()

# Prepare logging
config.logging.update_paths(parent_path=PROJECT_ROOT, for_logging=True)
_create_parent_dirs(config_as_dict=config.logging.asdict())


# Extract paths & params and set logging configs
paths = config.paths  # ready for import in other scripts
params = config.params  # ready for import in other scripts
logging.config.dictConfig(config.logging.asdict())  # in other scripts: import logging & logging.getLogger(__name__)

# Welcome (turn it off with SHOW_BANNER = false in config.toml, or just for you in _config.toml)
if getattr(config, "SHOW_BANNER", True):
    _w = 95
    print("\n" + ("*" * _w + "\n") * 2 + "\n" + f"{PROJECT_NAME:^{_w}}" + "\n" * 2 + ("*" * _w + "\n") * 2)

# Set the project root as working directory (turn it off with SET_WORKING_DIR = false in config.toml, or just for you
# in _config.toml)
if getattr(config, "SET_WORKING_DIR", True):
    _set_wd(PROJECT_ROOT)

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
