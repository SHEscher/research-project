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
**Temporary example files**: `scilaunch` added example data and literature to show how to use this project structure.
Review and delete them step by step with `scilaunch clean` (only list them with `scilaunch clean --list`).
<!-- /scilaunch:examples -->

## Git hooks

After cloning this repository, activate its git hooks once:

```shell
pre-commit install  # needs pre-commit (e.g., pip install pre-commit)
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
