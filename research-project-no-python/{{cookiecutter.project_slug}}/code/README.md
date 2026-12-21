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

### R

Initialize a new R-project in the project root of `{{ cookiecutter.project_slug }}` with `RStudio`.
R-scripts can be stored in `./code/Rscripts/`.

### Configs

Paths to data, parameter settings, etc. can be stored in the config file: `./code/configs/config.toml`

Private configs that contain, e.g., passwords, and therefore should not be shared,
or mirrored to a remote repository can be stored in: `./code/configs/_config.toml`.
All files named `_*.toml` in `./code/configs/` are ignored by git.
The tracked file `./code/configs/private_config.example.toml` shows which private entries the code expects
(with placeholder values). In a fresh clone of the project, copy it to `_config.toml` and fill in your values.

<!-- scilaunch:hint: Fill the config files with your data. -->

For *R*, `./code/Rscripts/configs.R` loads `config.toml` first, then the private files `_*.toml` in sorted order
(deep-merged). For other languages, a script must be implemented to use these config files in a similar way.

### Keep secrets save

Never commit passwords or API keys. Keep them in `./code/configs/_config.toml`, which is ignored by git.
Before pushing to a remote repository (e.g., GitHub or GitLab),
scan the git history for leaked secrets with [betterleaks](https://github.com/betterleaks/betterleaks)
(install it with, e.g., `pip install betterleaks-cli` or `brew install betterleaks`):

```shell
betterleaks git . --redact
```
{% if cookiecutter.init_git %}

Moreover, a pre-commit hook scans every commit (see `.pre-commit-config.yaml`).

Activate it once with `pre-commit install` (requires [pre-commit](https://pre-commit.com),
e.g., `pip install pre-commit`).
{% endif %}
## COPYRIGHT/LICENSE

<!-- scilaunch:placeholder:
One could add information about code sharing
(e.g., is the code published on GitLab or GitHub ...),
license and copy right issues
-->
