"""Tests for the configs of the `{{ cookiecutter.project_slug }}` package (`configs.py`)."""

# %% Import
from pathlib import Path

import pytest
from {{ cookiecutter.project_slug }} import configs

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o

PUBLIC_CONFIG = """
PROJECT_NAME = "test_project"

[paths]
DATA = "./data"
RESULTS = "./results"

[params]
learning_rate = 0.1
n_runs = 3
"""

PRIVATE_CONFIG = """
[paths]
DATA = "/mnt/private_data"

[service_x]
api_key = "PLACEHOLDER"
"""

LOCAL_CONFIG = """
[params]
learning_rate = 0.01
"""

# %% Test functions >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o


def test_project_name():
    """Test that the project configs are loaded."""
    assert configs.PROJECT_NAME == "{{ cookiecutter.project_slug }}"


def test_project_root():
    """Test that the project root is derived from the location of configs.py, not from the folder name."""
    # PROJECT_ROOT/code/{{ cookiecutter.project_slug }}/configs.py
    project_root = Path(configs.__file__).resolve().parents[2]
    assert Path(configs.PROJECT_ROOT) == project_root
    assert Path(configs.paths.PROJECT_ROOT) == project_root
    assert (project_root / "code" / "configs" / "config.toml").is_file()


def test_config_files_order(tmp_path):
    """Test that config.toml is loaded first, then the private files _*.toml in sorted order (no other files)."""
    for name in ["_local.toml", "config.toml", "_config.toml", "private_config.example.toml"]:
        (tmp_path / name).write_text("", encoding="utf-8")
    assert [file.name for file in configs._config_files(tmp_path)] == ["config.toml", "_config.toml", "_local.toml"]


def test_load_configs_deep_merge(tmp_path):
    """Test that private config files update nested entries of config.toml, and keep the other entries."""
    (tmp_path / "config.toml").write_text(PUBLIC_CONFIG, encoding="utf-8")
    (tmp_path / "_config.toml").write_text(PRIVATE_CONFIG, encoding="utf-8")
    (tmp_path / "_local.toml").write_text(LOCAL_CONFIG, encoding="utf-8")
    assert configs._load_configs(tmp_path) == {
        "PROJECT_NAME": "test_project",
        "paths": {"DATA": "/mnt/private_data", "RESULTS": "./results"},
        "params": {"learning_rate": 0.01, "n_runs": 3},
        "service_x": {"api_key": "PLACEHOLDER"},
    }


def test_load_configs_without_config_toml(tmp_path):
    """Test that a missing config.toml raises a clear error."""
    with pytest.raises(FileNotFoundError, match=r"config\.toml"):
        configs._load_configs(tmp_path)


def test_missing_entry_names_private_config():
    """Test that a missing config entry (e.g., from a missing private config file) gives a helpful error."""
    with pytest.raises(AttributeError, match=r"code/configs/_config\.toml"):
        _ = configs.config.no_such_entry


# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
