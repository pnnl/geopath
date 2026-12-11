project = 'geopath'
author = 'Kendall Mongird'
release = '1.0.0'
extensions = [
    'myst_nb',
    'sphinx.ext.autodoc',
    'sphinx.ext.napoleon',
    'sphinx.ext.mathjax',
    'sphinx_copybutton',
    'sphinx_design',
]

# Auto-generate heading anchors (e.g. #configuration-file) so links between
# markdown docs like [text](user_guide.md#some-heading) resolve.
myst_heading_anchors = 4

# Enable $...$ / $$...$$ LaTeX math syntax in markdown (rendered via MathJax,
# enabled above) -- used by the Formulation section of the User Guide.
myst_enable_extensions = [
    "dollarmath",
]

# quickstart.ipynb lives at the repo root (not under docs/) so it's easier
# to find and open directly -- docs/quickstart.ipynb is a symlink to it so
# Sphinx can still build/render it. MyST's cross-reference resolver checks
# `reftarget in env.all_docs` using the *post-symlink-resolved* path, which
# doesn't match the in-tree docname, so markdown links that point directly
# at quickstart.ipynb emit a harmless "Unknown source document"/"cross-
# reference target not found" warning even though the links and the built
# page both work correctly. Suppressed here rather than left unexplained.
suppress_warnings = [
    "myst.xref_missing",
]

# myst_nb: render the quickstart.ipynb notebook using its already-saved
# outputs rather than re-executing it on every docs build (the notebook is
# executed and committed separately -- see ../quickstart.ipynb and
# ../example_data/, both at the repo root).
nb_execution_mode = 'off'
# myst_nb registers its own parsers for .md and .ipynb; only need to add .rst
# here explicitly.
source_suffix = {
    '.rst': 'restructuredtext',
}
master_doc = 'about'
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

# Canonical base URL for the hosted GitHub Pages site (used for sitemap/
# canonical-link generation).
html_baseurl = 'https://pnnl.github.io/geopath/'

# Copy docs/_extra/index.html -> _build/html/index.html so static hosts
# (e.g. GitHub Pages) that look for a default index.html land on a redirect
# to the real homepage (about.html / master_doc, set above).
html_extra_path = ['_extra']

# --- Theme ---------------------------------------------------------------
# Furo: a modern, clean Sphinx theme with built-in light/dark mode, used by
# pip, jupyterlab-contrib, and many other current projects.
html_theme = 'furo'
html_title = 'geopath'

html_theme_options = {
    "sidebar_hide_name": False,
    "light_css_variables": {
        "color-brand-primary": "#2c5f8a",
        "color-brand-content": "#2c5f8a",
    },
    "dark_css_variables": {
        "color-brand-primary": "#6ea8d8",
        "color-brand-content": "#6ea8d8",
    },
    "source_repository": "https://github.com/pnnl/geopath",
    "source_branch": "main",
    "source_directory": "docs/",
}

# sphinx-copybutton: adds a one-click "copy" button to every code block, and
# strips the leading `$ ` / `>>> ` prompt characters so copied snippets run
# directly.
copybutton_prompt_text = r">>> |\$ "
copybutton_prompt_is_regexp = True

import os
import sys
sys.path.insert(0, os.path.abspath('../src'))
