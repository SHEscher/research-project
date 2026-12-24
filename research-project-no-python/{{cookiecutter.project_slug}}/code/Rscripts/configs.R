# Title: configs
# Description:  Configurations for the {{ cookiecutter.project_name }} project.
#               Reads config.toml and the private _*.toml files from the configs/ folder and provides
#               config, paths, params, PROJECT_NAME, and PROJECT_ROOT for use in R scripts.
#
# Usage:
#   source("code/Rscripts/configs.R")
#   # Then access: config, paths, params, PROJECT_NAME, PROJECT_ROOT
#   # Example: print(config$paths$data_dir) or print(PROJECT_ROOT)
#
# Note:
#   * store private configs (e.g., passwords, API keys) next to 'config.toml' in files named "_*.toml",
#     e.g., "code/configs/_config.toml" (see "private_config.example.toml"), which are ignored by git
#   * 'config.toml' is loaded first, then the private files in sorted order (deep-merged)
#   * the project root is the folder two levels above the configs/ folder (code/configs/),
#     unless 'paths.PROJECT_ROOT' is set in a config file
#   * the project root becomes the working directory, unless 'SET_WORKING_DIR = false' is set in a config file
#
# Author: Simon M. Hofmann
# GitHub: SHEscher
# Years: 2026

# Install/load RcppTOML for TOML parsing
if (!requireNamespace("RcppTOML", quietly = TRUE)) {
    install.packages("RcppTOML")
}
library(RcppTOML)

# --- Locate config files ---
# Resolve the path to the configs/ folder relative to this script's location
.configs_dir <- file.path(dirname(sys.frame(1)$ofile %||% "."), "..", "configs")
.configs_dir <- normalizePath(.configs_dir, mustWork = FALSE)

# If script location detection fails, fall back to project-relative path
if (!dir.exists(.configs_dir)) {
    .configs_dir <- "code/configs"
}

# --- Load and merge config.toml, then the private _*.toml files (sorted) ---
.merge_lists <- function(base, new) {
    # Recursively merge two nested lists; values in `new` replace the ones in `base`
    for (name in names(new)) {
        if (is.list(base[[name]]) && is.list(new[[name]])) {
            base[[name]] <- .merge_lists(base[[name]], new[[name]])
        } else {
            base[[name]] <- new[[name]]
        }
    }
    base
}

config <- list()
.config_files <- file.path(.configs_dir, "config.toml")
.config_files <- c(
    .config_files[file.exists(.config_files)],
    sort(list.files(.configs_dir, pattern = "^_.*\\.toml$", full.names = TRUE), method = "radix")  # C-locale order
)

if (length(.config_files) == 0) {
    warning("No config files (config.toml, _*.toml) found in: ", .configs_dir)
} else {
    for (.cf in .config_files) {
        .parsed <- parseTOML(.cf)
        config <- .merge_lists(config, .parsed)
    }
}

# --- Extract useful globals ---
PROJECT_NAME <- config$PROJECT_NAME

# Determine PROJECT_ROOT
if (!is.null(config$paths$PROJECT_ROOT)) {
    PROJECT_ROOT <- normalizePath(config$paths$PROJECT_ROOT, mustWork = FALSE)
} else {
    # The project root is two levels above the configs dir: PROJECT_ROOT/code/configs/
    PROJECT_ROOT <- normalizePath(file.path(.configs_dir, "..", ".."), mustWork = FALSE)
    config$paths$PROJECT_ROOT <- PROJECT_ROOT
}

# --- Resolve relative paths to absolute paths ---
.resolve_paths <- function(lst, parent_path) {
    # Resolve relative paths against the project root, recursion keeps the nesting of the config
    for (name in names(lst)) {
        val <- lst[[name]]
        if (is.list(val)) {
            lst[[name]] <- .resolve_paths(val, parent_path)
        } else if (is.character(val) && !startsWith(val, "/")) {
            # Relative paths are those starting with "./" or with a plain folder name
            # TODO: treat Windows absolute paths (C:/...) as absolute, they do not start with "/"
            candidate <- file.path(parent_path, val)
            if (grepl("^\\./|^[^/]", val)) {
                lst[[name]] <- normalizePath(candidate, mustWork = FALSE)
            }
        }
    }
    lst
}

config$paths <- .resolve_paths(config$paths, PROJECT_ROOT)

# --- Provide convenient access ---
paths <- config$paths
params <- config$params

# --- Set working directory to PROJECT_ROOT (turn it off with SET_WORKING_DIR = false in config.toml, or just for you
# in _config.toml) ---
if (!isFALSE(config$SET_WORKING_DIR) && dir.exists(PROJECT_ROOT)) {
    cat(sprintf("Current working dir:\t%s\n", getwd()))
    setwd(PROJECT_ROOT)
    cat(sprintf("New working dir:\t%s\n", getwd()))
}

# --- Welcome (turn it off with SHOW_BANNER = false in config.toml, or just for you in _config.toml) ---
.w <- 95
if (!isFALSE(config$SHOW_BANNER)) {
    cat(paste0(
        "\n", strrep("*", .w), "\n", strrep("*", .w), "\n\n",
        strrep(" ", max(0, (.w - nchar(PROJECT_NAME)) %/% 2)), PROJECT_NAME, "\n\n",
        strrep("*", .w), "\n", strrep("*", .w), "\n\n"
    ))
}

# Clean up helper objects
rm(list = intersect(
    c(".configs_dir", ".config_files", ".cf", ".parsed", ".w",
      ".merge_lists", ".resolve_paths"),
    ls(all.names = TRUE)
))
