"""Main parsing pipeline, using Lark as its frontend.

This provides a generic parser class that can parse
any grammar that's specified in ``src/xivasm/grammar/*.lark``.
"""

from lark import Lark, ParseTree, UnexpectedInput

from xivasm.common import Config
from xivasm.preprocessor import Origin, SyncLineMapper


class ParserError(Exception):
    """Raised when a parsing error occurs.

    Formats the error message to include filename, line, column,
    and source snippet when location details and context are provided.

    Attributes:
        msg: A descriptive error message explaining what went wrong.
        origin: The exact location in the source file where the error occurred.
        context: The specific line of code or text snippet surrounding the error.
        orig_exec: The underlying exception that triggered this error.
    """

    def __init__(
        self,
        msg: str,
        origin: Origin | None = None,
        context: str | None = None,
        orig_exc: Exception | None = None,
    ) -> None:
        self.msg = msg
        self.origin = origin
        self.context = context
        self.orig_exc = orig_exc
        if origin is not None and context is not None:
            super().__init__(
                f"{origin.filename}:{origin.line}:{origin.column}: {msg}\n{context}"
            )
        else:
            super().__init__(msg)


class Parser(Lark):
    """A custom wrapper around the Lark parser configured for xivasm.

    Args:
        config: The global compiler configuration that contains the grammar
            file path and parser type.
    """

    def __init__(self, config: Config) -> None:
        self._config = config
        assert (
            self._config.lark_parser_grammar_file is not None
        ), "no grammar file was specified"

        with open(
            self._config.lark_parser_grammar_file, "r", encoding="utf-8"
        ) as grammar_file:
            grammar = grammar_file.read()
            super().__init__(grammar=grammar, parser=self._config.lark_parser_type)

    def parse(self, mapper: SyncLineMapper) -> ParseTree:
        """Parses preprocessed source text into a parse tree.

        Intercepts Lark's built-in syntax errors and uses the line mapper
        to translate error coordinate back to the original source file.

        Args:
            mapper: The line mapper containing the preprocessed text and coordinate
                mappings

        Returns:
            The generated parse tree.

        Raises:
            ParserError: If the source text contains invalid syntax.
        """
        try:
            return super().parse(mapper.text)
        except UnexpectedInput as e:
            raw_line = e.line
            raw_col = e.column
            origin = mapper.get_original_pos(raw_line, raw_col)
            context = e.get_context(mapper.text)
            raise ParserError(
                "Unexpected input encountered ", origin, context, e
            ) from e
