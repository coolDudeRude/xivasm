import sys
from pathlib import Path

DOCS_SRC = Path(__file__).parent.resolve()
sys.path.insert(0, str(DOCS_SRC.parents[1] / "src"))
sys.path.insert(0, str(DOCS_SRC / "_ext"))

REPO_URL = "https://github.com/coolDudeRude/xivasm"


project = "xivasm"
copyright = "2026, Jian"
author = "Jian"

try:
    from importlib.metadata import version as _dist_version

    release = _dist_version("xivasm")
except Exception:
    release = "2.1.0"

version = ".".join(release.split(".")[:2])


extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "autoapi.extension",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx.ext.graphviz",
    "sphinx.ext.intersphinx",
    "sphinx_copybutton",
    "sphinx_design",
    "svm_lexer",
    "examplegen",
    "depgraph",
]


templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_store"]

examplegen_dir = "../../examples"
examplegen_output = "examples"
examplegen_exclude = ["Makefile", "*.cfg"]
examplegen_languages = {".s": "xivasm"}
examplegen_compile = {".s": ["xivasm.cli.svm", "-I", "include", "-g"]}
examplegen_compile_skip = ["*include/*"]
examplegen_sections = [
    {
        "dir": "../../src/xivasm/grammar",
        "output": "reference/grammar",
        "title": "Grammar source",
        "include": ["*.lark"],
    },
    {
        "dir": "../../src/xivasm/data",
        "output": "reference/macros",
        "title": "Preprocessor macros",
        "include": ["*.m4"],
    },
]


depgraph_package = "../../src/xivasm"
depgraph_output = "_generated/module-deps.dot"
depgraph_url_prefix = "../autoapi"
depgraph_external = True
depgraph_classes_output = "_generated/class-hierarchy.dot"

autoapi_type = "python"
autoapi_dirs = ["../../src"]
autoapi_own_page_level = "module"
autoapi_member_order = "bysource"
autoapi_python_class_content = "both"
autoapi_options = [
    "members",
    "undoc-members",
    "show-inheritance",
    "show-module-summary",
]
autoapi_ignore = ["*/__main__.py", "*/tests/*", "*/test_*.py", "*/conftest.py"]
autoapi_add_toctree_entry = False
napoleon_google_docstring = True
napoleon_numpy_docstring = False
napoleon_use_admonition_for_examples = True
napoleon_use_admonition_for_notes = True
default_role = "py:obj"


myst_enable_extensions = [
    "colon_fence",
    "deflist",
    "fieldlist",
    "html_admonition",
    "html_image",
    "tasklist",
]
myst_heading_anchors = 3

autodoc_default_options = {
    "members": True,
    "undoc-members": True,
    "show-inheritance": True,
    "member-order": "bysource",
}

autodoc_typehints = "signature"
add_module_names = False
python_maximum_signature_line_length = 72
toc_object_entries_show_parents = "hide"
napoleon_use_rtype = False
napoleon_use_ivar = True
autodoc_mock_imports = ["lark"]
intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "lark": ("https://lark-parser.readthedocs.io/en/latest/", None),
}

copybutton_prompt_text = r">>> |\.\.\. |\$ |In \[\d*\]: | {2,5}\.\.\.: | {5,8}: "
copybutton_prompt_is_regexp = True


LIGHT = dict(
    rosewater="#9a5a4c",
    flamingo="#9a4a4a",
    pink="#9c3d6e",
    mauve="#b24a00",
    red="#b3261e",
    maroon="#8a2a10",
    peach="#c25400",
    yellow="#8a6100",
    green="#3d7a2a",
    teal="#13707a",
    sky="#1b6fa8",
    sapphire="#1d659c",
    blue="#1a5fa8",
    lavender="#4a63b0",
    text="#1f2430",
    subtext1="#343b4a",
    subtext0="#4d5566",
    overlay2="#666e7f",
    overlay1="#7d8494",
    overlay0="#959bab",
    surface2="#b4b9c6",
    surface1="#cbcfd9",
    surface0="#dde0e7",
    base="#fbfaf9",
    mantle="#f2efed",
    crust="#ebe7e4",
)
DARK = dict(
    rosewater="#e8c4b8",
    flamingo="#d9a59a",
    pink="#d98cb3",
    mauve="#f08a2c",
    red="#f0655a",
    maroon="#c9542f",
    peach="#ff9e45",
    yellow="#f2c46d",
    green="#9fd07a",
    teal="#6fc6cf",
    sky="#9ad1ff",
    sapphire="#6fb0e8",
    blue="#80b9f3",
    lavender="#a9c4ff",
    text="#d8e2f0",
    subtext1="#c0cbdc",
    subtext0="#a3aec2",
    overlay2="#8793a8",
    overlay1="#717d93",
    overlay0="#5b667c",
    surface2="#3d4a63",
    surface1="#2a364c",
    surface0="#1b2638",
    base="#0b0f17",
    mantle="#07080c",
    crust="#111724",
)

SANS = (
    '"Inter", "Segoe UI", system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif'
)
MONO = '"JetBrainsMono Nerd Font", "FiraCode Nerd Font", "JetBrains Mono", "Fira Code", Consolas, monospace'

ADMONITION_COLOURS = dict(
    note="blue",
    hint="teal",
    tip="green",
    important="mauve",
    seealso="lavender",
    attention="peach",
    caution="maroon",
    warning="peach",
    danger="red",
    error="red",
)


def theme_vars(p: dict, *, dark: bool) -> dict:
    sel = p["surface0"] if dark else p["crust"]
    v = {
        "font-stack": SANS,
        "font-stack--headings": SANS,
        "font-stack--monospace": MONO,
        "code-font-size": "0.875rem",
        "api-font-size": "0.95rem",
        "sidebar-item-font-size": "0.95rem",
        "sidebar-caption-font-size": "0.78rem",
        "sidebar-item-spacing-vertical": "0.3rem",
        "toc-font-size": "0.95rem",
        "toc-title-font-size": "0.8rem",
        "toc-item-spacing-vertical": "0.5rem",
        "color-background-primary": p["base"],
        "color-background-secondary": p["mantle"],
        "color-background-hover": sel,
        "color-background-border": p["surface0"],
        "color-foreground-primary": p["text"],
        "color-foreground-secondary": p["subtext0"],
        "color-foreground-muted": p["overlay2"],
        "color-foreground-border": p["overlay0"],
        "color-highlight-on-target": p["yellow"] + "33",
        "color-problematic": p["red"],
        "color-brand-primary": p["mauve"],
        "color-brand-content": p["blue"],
        "color-card-border": p["surface0"],
        "color-card-background": p["base"],
        "color-card-marginals-background": p["mantle"],
        "color-header-background": p["mantle"],
        "color-header-border": p["surface0"],
        "color-header-text": p["text"],
        "color-sidebar-background": p["mantle"],
        "color-sidebar-background-border": p["surface0"],
        "color-sidebar-brand-text": p["text"],
        "color-sidebar-caption-text": p["overlay2"],
        "color-sidebar-link-text": p["subtext1"],
        "color-sidebar-link-text--top-level": p["subtext1"],
        "color-sidebar-item-background--current": sel,
        "color-sidebar-item-background--hover": sel,
        "color-sidebar-search-text": p["text"],
        "color-sidebar-search-background": p["base"],
        "color-sidebar-search-background--focus": p["base"],
        "color-sidebar-search-border": p["surface0"],
        "color-sidebar-search-icon": p["overlay1"],
        "color-toc-background": p["mantle"],
        "color-toc-title-text": p["overlay2"],
        "color-toc-item-text": p["subtext0"],
        "color-toc-item-text--hover": p["text"],
        "color-toc-item-text--active": p["mauve"],
        "color-code-background": p["crust"],
        "color-code-foreground": p["text"],
        "color-inline-code-background": p["surface0"] if dark else p["crust"],
        "color-api-background": p["mantle"],
        "color-api-background-hover": p["crust"],
        "color-api-overall": p["subtext0"],
        "color-api-name": p["blue"],
        "color-api-pre-name": p["overlay2"],
        "color-api-paren": p["overlay2"],
        "color-api-keyword": p["mauve"],
        "color-api-added": p["green"],
        "color-api-changed": p["peach"],
        "color-api-removed": p["red"],
        "color-admonition-background": p["surface0"] if dark else p["mantle"],
        "sd-color-card-border": p["surface0"],
        "sd-color-card-border-hover": p["mauve"],
        "sd-color-card-background": p["mantle"],
        "sd-color-card-text": p["text"],
        "sd-color-shadow": "transparent",
        "sd-color-tabs-label-active": p["mauve"],
        "sd-color-tabs-label-hover": p["mauve"],
        "sd-color-tabs-label-inactive": p["overlay2"],
        "sd-color-tabs-underline-active": p["mauve"],
        "sd-color-tabs-underline-hover": p["surface2"],
        "sd-color-tabs-underline": p["surface0"],
        "xv-version": f'"v{release}"',
    }
    for kind, colour in ADMONITION_COLOURS.items():
        v[f"color-admonition-title--{kind}"] = p[colour]
        v[f"color-admonition-title-background--{kind}"] = p[colour] + "26"
    v.update({f"ctp-{name}": hex_ for name, hex_ in p.items()})
    return v


_DIAGRAM_FONT = "Inter,Segoe UI,Helvetica,Arial,sans-serif"
_DIAGRAM_NODE = dict(
    shape="box",
    style="rounded,filled",
    fillcolor=DARK["mauve"],
    color=LIGHT["mauve"],
    fontcolor=DARK["mantle"],
    fontname=_DIAGRAM_FONT,
    fontsize="11",
    margin="0.15,0.08",
)
_DIAGRAM_EDGE = dict(
    color=LIGHT["overlay1"],
    fontcolor=LIGHT["overlay1"],
    fontname=_DIAGRAM_FONT,
    fontsize="10",
    arrowsize="0.8",
)
graphviz_output_format = "svg"
graphviz_dot_args = [
    "-Gbgcolor=transparent",
    f"-Gfontname={_DIAGRAM_FONT}",
    f"-Gfontcolor={LIGHT['overlay1']}",
    f"-Gcolor={LIGHT['overlay1']}",
    *(f"-N{k}={v}" for k, v in _DIAGRAM_NODE.items()),
    *(f"-E{k}={v}" for k, v in _DIAGRAM_EDGE.items()),
]


pygments_style = "xonotic.XonoticLight"
pygments_dark_style = "xonotic.XonoticDark"


html_theme = "furo"
html_title = project
html_static_path = ["_static"]
html_css_files = ["custom.css"]
html_js_files = ["listing.js"]

html_theme_options = {
    "navigation_with_keys": True,
    "light_css_variables": theme_vars(LIGHT, dark=False),
    "dark_css_variables": theme_vars(DARK, dark=True),
}

if REPO_URL:
    html_theme_options.update(
        source_repository=REPO_URL.rstrip("/") + "/",
        source_branch="main",
        source_directory="docs/source/",
        top_of_page_buttons=["view", "edit"],
        footer_icons=[
            {
                "name": "GitHub",
                "url": REPO_URL,
                "html": """
                    <svg stroke="currentColor" fill="currentColor" stroke-width="0" viewBox="0 0 16 16">
                        <path fill-rule="evenodd" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"></path>
                    </svg>
                """,
                "class": "",
            }
        ],
    )
