import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # Exploration of `{{ cookiecutter.project_slug }}`

    Running analyses and simulations of `{{ cookiecutter.project_slug }}`

    ___

        Author:  {{ cookiecutter.full_name | replace("\\", "\\\\") | replace('"', '\\"') }}
        Years:   {% now 'local', '%Y' %}

    ___
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Setup
    """)
    return


@app.cell
def _():
    # Import my {{ cookiecutter.project_slug }} package and other modules
    from pathlib import Path

    import marimo as mo
    import numpy as np
    from {{ cookiecutter.project_slug }}.configs import config, params, paths

    # Note that marimo must run in the project environment in order to import your package
    return Path, config, mo, np, params, paths


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Analyse
    """)
    return


@app.cell
def _(Path, config, np, params, paths):
    print("Current WD:", Path.cwd())
    # Never print secret values (e.g., API keys from code/configs/_config.toml), only whether they are set
    print("API key for service x is set:", hasattr(config, "service_x") and bool(config.service_x.api_key))

    print("array:", np.array([1, 2, 3]))

    print(f"{paths.results.GLM}/{params.weight_decay}/")
    return


@app.cell
def _(paths):
    # List all nested paths
    paths.show()
    return


@app.cell
def _(params):
    # Look for a specific parameter
    params.show()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Intermediate summary
    This is an intermediate summary of the analysis.
    We find this and that ...
    """)
    return


if __name__ == "__main__":
    app.run()
