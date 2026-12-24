# Research-Project – a cookiecutter template for research projects

![version](https://img.shields.io/badge/template_version-3.1.0-brightgreen.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

This is a [cookiecutter](https://cookiecutter.readthedocs.io/en/stable/) template for (scientific) **research projects**.

## Usage

This template is used by [`scilaunch`](https://github.com/SHEscher/scilaunch) (a `cookiecutter` wrapper for scientific research projects):

```shell
# Install scilaunch
pip install -U scilaunch

# Create a new project in current folder
scilaunch

# alternatively link to parent folder
scilaunch path/to/parent/folder
```

The template can also be employed directly with [`cookiecutter`](https://github.com/cookiecutter/cookiecutter) using:

```shell
cookiecutter gh:SHEscher/research-project
```

However, ideally use this template with `scilaunch` to create your project, since there is some additional magic happening in the background.
If the installed `scilaunch` is too old for the template, the template stops before the first question and shows how to update `scilaunch`.

### Template variables

- `project_name` is free text. The default `project_slug` derives from it (`Brain Age "BA" Müller Study` → `brain_age_ba_muller_study`; a name that starts with a digit gets the prefix `project_`: `2026 Pilot` → `project_2026_pilot`). The slug names the project folder and the Python package, so it must be a valid Python module name (letters, digits and `_`).
- `full_name` and `email` default to placeholders (`NAME LASTNAME`, `NAME@EXAMPLE.com`). Set your own defaults in `~/.cookiecutterrc` (`scilaunch` creates it on its first run). `email` may be empty, then it is left out of the project files.
- `python_version` (comprehensive variant) is a choice of 3.11 to 3.15 (default 3.14). It becomes the minimum Python version of the project.
- `example_files` (comprehensive and no-python variants, default yes) adds example files that show how to use the project structure: example data and literature, and in the comprehensive variant example code. They are left out of the first commit and can be reviewed and deleted later with `scilaunch clean`. Answer no to start without them.
- With `init_git`, the project gets its own git repository with a first commit (also when it is created inside another repository). If a git step fails, the project is kept and the remaining steps are printed to finish by hand.

And this is an excerpt of what you get:

```text
🚀 yourgreatstudy/
├── 📄 README.md
├── 📄 CITATION.cff
├── 📂 code
│   ├── 📁 Rscripts
│   ├── 📁 configs
│   ├── 📂 notebooks
│   │   └── 🐍 yourgreatstudy.ipynb
│   ├── 📁 tests
│   └── 📂 yourgreatstudy
│       ├── 🐍 __init__.py
│       └── 📁 preprocessing
├── 📂 data
│   ├── 📋 participants.tsv
│   ├── 📁 sub-01
│   ├── 📁 sub-02
│   └── 📁 sub-03
├── 📂 literature
│   ├── 📁 pdfs
│   └── 📙 yourgreatstudy.bib
├── 📂 organization
│   ├── 📁 ethics
│   ├── 📁 participation_forms
│   ├── 📁 preregistration
├── 📂 publications
│   ├── 📁 articles
│   ├── 📁 poster
│   └── 📁 presentations
├── 📄 pyproject.toml
└── 📂 results
    └── 📁 datavisualization
```

## TODO's

- [x] Option to add multiple authors (`scilaunch add author`)
- [ ] Option to add project keywords
- [ ] Optional: Add examples for other data types than MRI, including simulation studies
- [ ] ...

## Credits

Thanks to [audreyfeldroy](https://github.com/audreyfeldroy) for her inspiration with her [cookiecutter-pypackage](https://github.com/audreyfeldroy/cookiecutter-pypackage) and the great [cookiecutter](https://github.com/cookiecutter/cookiecutter) package in general.
