# {{ cookiecutter.project_name }}

    Period:     {% now 'local', '%Y-%m' %} - ...
    Status:     work in progress

    Author(s):  {{ cookiecutter.full_name }}
{%- if cookiecutter.email %}
    Contact:    {{ cookiecutter.email }}
{%- endif %}

***

![Last update](https://img.shields.io/badge/last_update-{% now 'local', '%b_%d,_%Y' %}-green)
[![🚀 scilaunch](https://img.shields.io/badge/based%20on-🚀%20scilaunch-salmon "🚀")](https://shescher.github.io/scilaunch/)

<!-- scilaunch:hint:
In general, one can add READMEs in nearly every folder.
The guiding principle should always be that any person who is not familiar with the project can find their way exclusively via the READMEs
– 'This may be you one day'
-->

## Project description

{{ cookiecutter.project_short_description }}

## Project structure

<!-- scilaunch:placeholder:
A brief description of the project's folder structure (Where is what?).
Anticipate new lab members who are supposed to be able to orientate within this structure without your help.
At the same time, avoid too detailed descriptions.
Down the folder structure, there are supposed to be further READMEs explaining subsequent folders & data.
-->

<!-- scilaunch:examples -->
**Temporary example files**: `scilaunch` added example data, literature, and code to show how to use this project structure.
Review and delete them step by step with `scilaunch clean` (only list them with `scilaunch clean --list`).
<!-- /scilaunch:examples -->

## Install research code as a package
{% if cookiecutter.package_manager == "pixi" %}
This project uses [pixi](https://pixi.sh) to manage its environment
(Python {{ cookiecutter.python_version }} from conda-forge, see `[tool.pixi]` in `pyproject.toml`).
To create the environment, run in the project root:

```shell
pixi install
```

This installs the code of the research project as a `Python` package,
together with the development tools (`dev` dependency group in `pyproject.toml`).

Run commands in the environment with `pixi run`, e.g., `pixi run pytest`, or activate it with `pixi shell`.

Add packages with `pixi add <package>` (conda-forge) or `pixi add --pypi <package>` (PyPI).

To manage *R* with pixi, too, uncomment `r-base` in `pyproject.toml`.
{% elif cookiecutter.package_manager == "uv" %}
This project uses [uv](https://docs.astral.sh/uv/) to manage its environment
(the Python version is pinned in `.python-version`).
To create the environment in `.venv/`, run in the project root:

```shell
uv sync
```

This installs the code of the research project as a `Python` package,
together with the development tools (`dev` dependency group in `pyproject.toml`).

Run commands in the environment with `uv run`, e.g., `uv run pytest`,
or activate it with `source .venv/bin/activate` (Windows: `.venv\Scripts\activate`).

Add packages with `uv add <package>`.
{% elif cookiecutter.package_manager == "conda" %}
In case there is no project-related conda environment yet, create one for the project:

```shell
conda create -n {{ cookiecutter.project_slug[:4]}}_{{cookiecutter.python_version[:4] }} python={{ cookiecutter.python_version }}
```

And activate it:

```shell
conda activate {{ cookiecutter.project_slug[:4]}}_{{cookiecutter.python_version[:4] }}
```

Then install the code of the research project as a `Python` package,
together with the development tools (`dev` dependency group in `pyproject.toml`):

```shell
# assuming your current working directory is the project root
pip install --upgrade pip  # dependency groups require pip >= 25.1
pip install -e . --group dev
```
{% elif cookiecutter.package_manager == "pip" %}
In case there is no virtual environment yet, create one with Python {{ cookiecutter.python_version }} in the project root:

```shell
python{{ cookiecutter.python_version }} -m venv .venv  # Windows: py -{{ cookiecutter.python_version }} -m venv .venv
```

And activate it:

```shell
source .venv/bin/activate  # Windows: .venv\Scripts\activate
```

Then install the code of the research project as a `Python` package,
together with the development tools (`dev` dependency group in `pyproject.toml`):

```shell
pip install --upgrade pip  # dependency groups require pip >= 25.1
pip install -e . --group dev
```
{% else %}
Create a project-specific environment with Python {{ cookiecutter.python_version }}
with a tool of your choice (e.g., [pixi](https://pixi.sh), [uv](https://docs.astral.sh/uv/), `conda`, or `python -m venv`), and activate it.
Then install the code of the research project as a `Python` package,
together with the development tools (`dev` dependency group in `pyproject.toml`):

```shell
# assuming your current working directory is the project root
pip install -e . --group dev  # requires pip >= 25.1
```
{% endif %}
{% if cookiecutter.package_manager == "pixi" -%}
**Note**: pixi installs the research code in editable mode (`editable = true` in `pyproject.toml`),
{%- elif cookiecutter.package_manager == "uv" -%}
**Note**: `uv sync` installs the research code in editable mode,
{%- else -%}
**Note**: The research code is installed in editable mode (`-e`),
{%- endif %}
i.e., changes to the code take effect without reinstalling the package.
Moreover, the code finds the research data through the project's folder structure,
so keep the editable install.

*R*-projects should be initialized in the project root `.` with, e.g., `RStudio` as *existing directory*.
Corresponding *R*-scripts can be stored in `./code/Rscripts/`

Similarly, use this structure for Matlab or other programming languages, which are employed in this project.

## Git hooks

After cloning this repository, activate its git hooks once:

```shell
{%- if cookiecutter.package_manager == "pixi" %}
pixi run pre-commit install
{%- elif cookiecutter.package_manager == "uv" %}
uv run pre-commit install
{%- else %}
pre-commit install  # in the activated environment (or install it first: pip install pre-commit)
{%- endif %}
```

They check each commit for secrets (e.g., passwords) and for data files outside `data/`.
To commit a data file on purpose, see the hook `no-data-files` in `.pre-commit-config.yaml`.

## Publications

<!-- scilaunch:placeholder: List publications that resulted from this project (including papers, posters, talks, ...) -->

## Preregistration

<!-- scilaunch:placeholder: If applicable, was the project pre-registered and if yes, when and where (link) -->

## Contributors/Collaborators

<!-- scilaunch:placeholder:
Name people who are involved in this project, their position and/or contribution.
Optional: add contact data.
-->

***

*Based on the [🚀 scilaunch](https://shescher.github.io/scilaunch/ "🚀") project structure.*

<!-- scilaunch:agents:
For AI assistants: Check out `scilaunch -h` to help the user set up their project structure.
Each folder's README.md explains what belongs there.
-->
