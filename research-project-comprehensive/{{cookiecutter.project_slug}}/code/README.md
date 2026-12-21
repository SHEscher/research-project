# {{ cookiecutter.project_name }} – **code**

    Last update:    {% now 'local', '%B %d, %Y' %}
    Status:         work in progress

***

## Description

<!-- scilaunch:placeholder:
List relevant information one needs to know about the code of this research project.
For instance, one could describe the computational model that was applied,
and which statistical approach has been chosen for.
-->

## Preprocessing

<!-- scilaunch:placeholder:
General information regarding preprocessing could be written in the data [README.md](../data/README.md).
One could add here more implementation-specific information (e.g., which toolboxes were used).
-->

## Codebase

<!-- scilaunch:placeholder:
Refer to the corresponding code/scripts written for the analysis/simulation/etc.
Which languages (Python, R, Matlab, ...) were used?
Are there specific package versions that one should take care of?
Or is there a container (e.g., Docker) or virtual environment?
-->

### Python

Python code (in the structure of a python package) is stored in `./code/{{ cookiecutter.project_slug }}/`

To install the research code as a package, run the following code in the project root directory
(see also the main [README.md](../README.md)):

```shell
{%- if cookiecutter.package_manager == "pixi" %}
pixi install
{%- elif cookiecutter.package_manager == "uv" %}
uv sync
{%- else %}
pip install -e . --group dev  # requires pip >= 25.1
{%- endif %}
```

{% set run = {"pixi": "pixi run ", "uv": "uv run "}.get(cookiecutter.package_manager, "") -%}
{% if cookiecutter.notebook == "marimo" -%}
#### marimo notebooks

[marimo](https://marimo.io) notebooks are stored as plain Python files in `./code/notebooks/`
(`marimo` comes with the `dev` dependency group).
To open the example notebook, run in the project root{% if not run %} (in the activated environment){% endif %}:

```shell
{{ run }}marimo edit code/notebooks/explore_{{ cookiecutter.project_slug }}.py
```

Do not name a notebook like the package (`{{ cookiecutter.project_slug }}.py`), since it would shadow the package import.
marimo stores cell outputs in `__marimo__/` next to the notebooks, which is git-ignored.
{%- else -%}
#### Jupyter Notebooks

Jupyter notebooks are stored in `./code/notebooks/`

To run them in the project environment, it must be registered as Jupyter kernel (`ipykernel` comes with the `dev` dependency group).
If `scilaunch` set up the environment, this is already done. Otherwise, run in the project root{% if not run %} (in the activated environment){% endif %}:

```shell
{{ run }}python -m ipykernel install --user --name {{ cookiecutter.project_slug }}
```
{%- endif %}

### R

Initialize a new R-project in the project root of `{{ cookiecutter.project_slug }}` with `RStudio`.
R-scripts can be stored in `./code/Rscripts/`.
Use R-packages in Python with, e.g., [rpy2](https://rpy2.github.io/), or use Python packages in R using,
e.g., [reticulate](https://rstudio.github.io/reticulate/).

### Configs

Paths to data, parameter settings, etc. are stored in the config file: `./code/configs/config.toml`

Private configs that contain, e.g., passwords, and therefore should not be shared,
or mirrored to a remote repository can be stored in: `./code/configs/_config.toml`.
All files named `_*.toml` in `./code/configs/` are ignored by git.
The tracked file `./code/configs/private_config.example.toml` shows which private entries the code expects
(with placeholder values). In a fresh clone of the project, copy it to `_config.toml` and fill in your values.

The script in `./code/{{ cookiecutter.project_slug }}/configs.py` (or `./code/Rscripts/configs.R` for R) loads `config.toml` first,
then the private files `_*.toml` in sorted order; their values update (deep-merge) the values of `config.toml`.
Paths are relative to the project root (the folder that contains `code/`).
Keep the config files and the script in the places where they are.

To use your configs in your `Python` scripts, do the following:

```python
from {{ cookiecutter.project_slug }}.configs import config, paths

# check out which paths are set in config.toml
paths.show()

# get the path to data
path_to_data = paths.DATA

# Get parameter from config
weight_decay = config.params.weight_decay

# Get private parameter from config (never print or log its value)
api_key = config.service_x.api_key
```

In `R`, you can use the `config` object in a similar way:

```R
source("code/Rscripts/configs.R")
path_to_data <- config$paths$DATA
weight_decay <- config$params$weight_decay
```

<!-- scilaunch:hint: Fill the config files with your data. -->

For other programming languages, corresponding scripts must be implemented to use these config files in a similar way.

### Keep secrets save

Never commit passwords or API keys. Keep them in `./code/configs/_config.toml`, which is ignored by git.
Before pushing to a remote repository (e.g., GitHub or GitLab),
scan the git history for leaked secrets with [betterleaks](https://github.com/betterleaks/betterleaks):

```shell
betterleaks git . --redact
```
{% if cookiecutter.init_git %}
`betterleaks` comes with the `dev` dependency group (see above){% if cookiecutter.package_manager == "pixi" %},
so run it in the project environment (`pixi run betterleaks ...`){% elif cookiecutter.package_manager == "uv" %},
so run it in the project environment (`uv run betterleaks ...`){% endif %}.

Moreover, a pre-commit hook scans every commit (see `.pre-commit-config.yaml`).

In a fresh clone of this repository, activate the hook once with
{% if cookiecutter.package_manager == "pixi" %}`pixi run pre-commit install`{% elif cookiecutter.package_manager == "uv" %}`uv run pre-commit install`{% else %}`pre-commit install`{% endif %}.
{% else %}
Install it with `pip install betterleaks-cli`.
{% endif %}
## COPYRIGHT/LICENSE

<!-- scilaunch:placeholder:
One could add information about code sharing
(e.g., is the code published on GitLab or GitHub ...),
license and copy right issues
-->
