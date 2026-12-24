# Changelog

The changes of each version of the research-project template. Each version is also a GitHub release:
<https://github.com/SHEscher/research-project/releases>

## 4.0.0

### Breaking changes

- Needs **scilaunch 0.6** or newer (`uv tool upgrade scilaunch` or `pip install -U scilaunch`). Older versions stop before the first question with an update hint.
- `.scilaunch` is now committed with the project and records the template (name, creation date, version, commit). The example files and the notes about them are listed in the local file `.scilaunch.examples`, which git ignores.
- The question for the project's version is gone (the comprehensive `pyproject.toml` starts at `0.1.0`).

### New

- A yes/no question `example_files` (comprehensive, no-python): without examples, the project starts without example data, literature, code and the notes about them.
- A pre-commit hook `no-data-files` stops commits of data files (e.g., `.csv`, `.xlsx`, `.rds`, `.nii.gz`) outside `data/`, `results/` and `organization/`. To commit one on purpose, run `SKIP=no-data-files git commit`, or add its path to the hook's `exclude`.
- nbstripout removes outputs from Jupyter notebooks before each commit.
- `SHOW_BANNER` and `SET_WORKING_DIR` in `code/configs/config.toml` turn off the banner and the change of the working directory when the configs are loaded (per person in `_config.toml`).
- The no-python variant tags its example files for `scilaunch clean`, and the lite variant writes a `.scilaunch` too.
- The example entry of the project's BibTeX file is added only with example files, and `scilaunch clean` removes it.
- `data/README.md` notes that the project's LICENSE covers the code, not necessarily the data.

### Fixes

- The git ignore rules that protect data and secrets are the same in all variants: lite now ignores private configs (`code/configs/_*.toml`) and tracks its BibTeX files. `.RData`, `.Renviron` and `.env.*` are ignored, RStudio project files (`*.Rproj`) are kept, and `lib/` only applies at the project root.
- A project name that starts with a digit gets a valid default slug (`2026 Pilot` → `project_2026_pilot`), and one-letter slugs are valid.
- With `PROJECT_ROOT` set in a config file, the paths in `configs.py` are absolute too.
- The example notebook ships with the cell ids that nbstripout sets.

### Internal

- The three variants share their hook code in `shared/hooks_common.py`.

## Before 4.0.0

See the tags (e.g., `3.1.0`) and the git history.
