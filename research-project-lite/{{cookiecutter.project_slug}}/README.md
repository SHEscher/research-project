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

*In general, one can add READMEs in nearly every folder.
The guiding principle should always be that any person who is not familiar with the project can find their way exclusively via the READMEs
– 'This may be you one day'*

## Project description

{{ cookiecutter.project_short_description }}

## Project structure

*A brief description of the project's folder structure (Where is what?).
Anticipate new lab members who are supposed to be able to orientate within this structure without your help.
At the same time, avoid too detailed descriptions.
Down the folder structure, there are supposed to be further READMEs explaining subsequent folders & data.*

## Publications

*List publications resulted from this project (including papers, posters, talks, ...)*

## Preregistration

*If applicable, was the project pre-registered and if yes, when and where (link)*

## Contributors/Collaborators

*Name people who are involved in this project, their position and/or contribution.
Optional: add contact data.*

***

*Based on the [🚀 scilaunch](https://shescher.github.io/scilaunch/ "🚀") project structure.*
