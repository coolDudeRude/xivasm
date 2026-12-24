"""Common configuration options and utility functions for xivasm.

Provides the global `Config` dataclass used across compilation stages
and helper functions for locating package resources.
"""

from dataclasses import dataclass, field
from importlib.abc import Traversable
from importlib.resources import files


@dataclass(frozen=True)
class Config:
    """Configuration options for the compiler pipeline.

    Holds global assembler and compiler options passed across various stages
    in the compilation process.

    Attributes:
        input_files: List of input file paths.
        output_file: Name of the generated output file. Defaults to "a.cfg".
        language_type: Specifies the grammar name of the source file. Defaults
            to "svm".
        expand_macros_only: Stops execution after the preprocessing state if True.
        generate_debug_info: Adds debug information (symbol name, addresses, origin)
            to the generated script if True.
        verbose_logging_level: Logging verbosity level.
        preprocessor_macrolib: Path to the file defining GNU M4 macros.
        preprocessor_includes: Directories to search for include() macro in GNU M4.
        preprocessor_macros: List of macros passed to GNU M4.
        lark_parser_type: The parsing algorithm Lark should use (e.g., "earley", "lalr").
        Defaults to "lakr".
        lark_parser_grammar_file: Path to the Lark grammar file defining the syntax.
    """

    # --- Standard options ---
    input_files: list[str] = field(default_factory=list)
    output_file: str = "a.cfg"
    language_type: str = "svm"
    expand_macros_only: bool = False
    generate_debug_info: bool = False
    verbose_logging_level: int = 0

    # --- Preprocessor Options ---
    preprocessor_macrolib: str | None = None
    preprocessor_includes: list[str] = field(default_factory=list)
    preprocessor_macros: list[str] = field(default_factory=list)

    # --- Parser Options ---
    lark_parser_type: str = "lalr"
    lark_parser_grammar_file: str | None = None


def get_resource_path(relative_path: str) -> Traversable:
    """Returns the path to a file inside the package directory.

    Args:
        relative_path: Path relative to the package root ``src/xivasm``

    Returns:
        The path object pointing to the requested file inside the package.
    """
    return files("xivasm").joinpath(relative_path)
