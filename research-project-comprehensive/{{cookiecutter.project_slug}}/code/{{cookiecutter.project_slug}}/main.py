"""
Main module for {{ cookiecutter.project_slug }}.

Author: {{ cookiecutter.full_name | replace("\\", "\\\\") | replace('"', '\\"') }}
Years: {% now 'local', '%Y' %}
"""

# %% Import
import logging

from {{ cookiecutter.project_slug }}.configs import config, params, paths

# %% Set global vars & paths >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o
logger = logging.getLogger(__name__)


# %% Functions >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o


def main():
    """
    Run the example entry point of the template.

    It reads a private config entry (without printing the value), prints a path built from the public config, and
    writes a log message. Replace the body with your own analysis.
    """
    # First, we extract a variable from the config object.
    # The variable 'service_x.api_key' comes from the private config file `code/configs/_config.toml` (git-ignored).
    # Never print or log secret values, only whether they are set.
    try:
        api_key = config.service_x.api_key
    except AttributeError:
        print(
            "No API key for service x found. Copy 'code/configs/private_config.example.toml' "
            "to 'code/configs/_config.toml' and fill in your key."
        )
    else:
        print(f"API key for service x is set: {bool(api_key)}")

    # Print a placeholder path from the paths object, which was generated from the (public) config file: `config.toml`.
    print(f"{paths.results.GLM}/{params.weight_decay}/")

    # Finally, see how the pre-configured logger works
    logger.info(
        "My first log entry. Use pre-configured loggers! You can change logging.configs in 'code/configs/config.toml'"
    )


# %% __main__  >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o

if __name__ == "__main__":
    # Run main
    main()

# o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o >><< o END
