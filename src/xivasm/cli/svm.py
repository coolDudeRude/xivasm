"""Command-Line interface and main entry point for the xivasm assembler.

Executes the assembly pipeline across four main stages: preprocessing, parsing,
symbol table construction, code generation for target virtual machine (stackvm).
"""

import sys

import click

from xivasm import __version__
from xivasm.backends.base import BackendError
from xivasm.backends.svm import SVMCodeGenerator, SVMSymbolTableBuilder
from xivasm.common import Config, get_resource_path
from xivasm.logger import logger, ppformat, setup_logger
from xivasm.parser import Parser, ParserError
from xivasm.preprocessor import PreprocessingError, Preprocessor, PreprocessorError


@click.command(help="Assembler for stackvm-xonotic")
@click.version_option(version=__version__, message="%(prog)s %(version)s")
@click.argument("file", nargs=1, required=True, type=click.Path(exists=True))
@click.option(
    "-o",
    "--output",
    default="a.cfg",
    show_default=True,
    help="Output file",
    type=click.Path(),
)
@click.option(
    "-E",
    "preprocess_only",
    is_flag=True,
    help="Preprocess only, without assembling",
)
@click.option(
    "-D",
    "macros",
    multiple=True,
    help="Define macros for m4. (like -DX=200 or -D__UNIX__)",
)
@click.option(
    "-I",
    "--include",
    "includes",
    multiple=True,
    type=click.Path(exists=True),
    help="Directories which m4 should look for includes",
)
@click.option("-v", "--verbose", count=True, help="Enable assembler debug information")
@click.option(
    "-g", "debug_build", is_flag=True, help="Generate program with debug information"
)
def main(
    file: str,
    output: str,
    preprocess_only: bool,
    macros: tuple[str, ...],
    includes: tuple[str, ...],
    verbose: int,
    debug_build: bool,
) -> None:
    """Assembles a source assembly file into stackvm xonotic instructions.

    Args:
        file: Path to the input assembly source file.
        output: Destination output filename, Defaults to 'a.cfg'.
        preprocess_only: If True, halts after macro expansion and outputs preprocssed text.
        macros: Tuple of macros definition strings passed to M4 (e.g, ('FOO=BAR',)).
        includes: Tuple of directory paths to search for M4 include files.
        verbose: Verbosity counter for debug logging output.
        debug_build: If True, embeds symbols metadata comments into generated code.
    """
    setup_logger(verbose)

    macros_library = get_resource_path("data/directives.m4")
    grammar_file = get_resource_path("grammar/svm.lark")

    config = Config(
        input_files=[file],
        output_file=output,
        expand_macros_only=preprocess_only,
        generate_debug_info=debug_build,
        verbose_logging_level=verbose,
        preprocessor_macrolib=str(macros_library),
        preprocessor_macros=[
            "__SVM__",  # Enable stackvm specific macros
            f"__AS_VERSION__={__version__}",
            f"__M4_VERSION__={Preprocessor.get_version()}",
            f"__FILENAME__={file.rpartition('/')[-1]}",
        ],
        lark_parser_grammar_file=str(grammar_file),
    )
    logger.debug("Created base config:\n%s", ppformat(config))

    # Stage 1: Preprocess The Input File
    try:
        preprocessor = Preprocessor(config)
        mapper = preprocessor.process(
            config.input_files[0], macros=list(macros), includes=list(includes)
        )
        logger.debug(
            "Successfully created syncline map for %s:\n%s",
            config.input_files[0],
            ppformat(mapper.line_map),
        )
        if config.expand_macros_only:
            logger.info("Will only be preprocessing %s", config.input_files[0])
            if config.output_file == "a.cfg":
                print(mapper.text)
                return

            logger.info("Writing preprocessed output to %s", config.output_file)
            with open(config.output_file, "w") as outfile:
                outfile.write(mapper.text)
            return

    except (PreprocessorError, PreprocessingError) as e:
        logger.error("%s", e.msg)
        sys.exit(1)

    # Stage 2: Parse The Processed File
    try:
        parser = Parser(config)
        logger.info("Parsing %s", config.input_files[0])
        parse_tree = parser.parse(mapper)
        logger.debug("Created parse tree:\n%s", parse_tree.pretty(indent_str=" " * 4))
    except ParserError as e:
        logger.error("%s%s\n%s", e.msg, e.origin, e.context)
        sys.exit(1)

    try:
        # Stage 3: Generate the symbol table
        builder = SVMSymbolTableBuilder(config)
        builder.visit(parse_tree)
        logger.debug("Symbol Table:\n%s", ppformat(builder.symbols))

        # Stage 4: Generate the program
        code_gen = SVMCodeGenerator(
            config,
            builder.symbols,
            root_scope=builder.root_scope,
            token_scopes=builder.token_scopes,
        )
        code = code_gen.transform(parse_tree)
    except BackendError as e:
        logger.error("%s: %s", e.origin, e.msg)
        sys.exit(1)

    # Store the program to disk.
    logger.info("Writing generated code to %s", config.output_file)
    with open(config.output_file, "w", encoding="utf-8") as outfile:
        outfile.write(code)


if __name__ == "__main__":
    main()
