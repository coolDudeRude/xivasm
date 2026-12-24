"""Base classes and utility functions for writing custom backends.

Provides core abstractions for Lark parse-tree visitor, transformers,
symbol tracking, and position resolution relative to preprocessor sync
line markers.
"""

from dataclasses import dataclass, field

from lark import Token, Transformer, Visitor

from xivasm.preprocessor import Marker, Origin


@dataclass(frozen=True)
class Symbol:
    """Represents a named memory symbol with an address and source location.

    Attributes:
        address: Memory address assigned to the symbol, or None if unresolved.
        name: Identifier name of the symbol, or None if unnamed.
        origin: Source location where the symbol was defined.
    """

    address: int | None = None
    name: str | None = None
    origin: Origin = field(default_factory=Origin)

    def __str__(self) -> str:
        return f"{self.name}[{self.address}]@{self.origin}"

    def __repr__(self) -> str:
        return self.__str__()


def get_origin(marker: Marker, token: Token) -> Origin:
    """Converts a token's relative position into an absolute source origin.

    Args:
        marker: The sync line marker active at the token's location.
        token: The lark token to calculate origin coordinates for.

    Returns:
        An Origin instance pointing to the original source position.
    """
    token_line_num = token.line if token.line is not None else 0
    line = token_line_num - marker.line - 1 + marker.offset
    column = token.column if token.column is not None else 0
    return Origin(line=line, filename=marker.filename, column=column)


class BackendError(Exception):
    """Raised when an error occurs within a backeend stage.

    Attributes:
        msg: A descriptive error message.
        token: The token associated with the error, if available.
        origin: The source origin location where the error occurred.
    """

    def __init__(
        self, msg: str, token: Token | None = None, origin: Origin | None = None
    ):
        self.msg = msg
        self.token = token
        self.origin = origin

        if origin is not None:
            super().__init__(f"{origin}: {msg}")
        else:
            super().__init__(msg)


class BaseVisitor(Visitor):
    """Base parse tree visitor with preprocessor sync line marker tracking.

    Attributes:
        current_marker: The most recently encountered sync line marker.
    """

    def __init__(self) -> None:
        super().__init__()
        self.current_marker = Marker()

    def syncline_marker(self, tree) -> None:
        """Updates the active sync line marker during AST traversal.

        Args:
            tree: The parse tree node representing a sync line marker.
        """
        assert tree.data == "syncline_marker"
        tokens = tree.children
        marker_line = tokens[0].line
        line_offset = int(tokens[0].value)
        if len(tokens) == 2:
            file: str = tokens[1].value.strip('"')
        else:
            file = self.current_marker.filename

        self.current_marker = Marker(
            line=marker_line, filename=file, offset=line_offset
        )


class BaseTransformer(Transformer):
    """Base AST transformer with preprocessor sync line marker tracking.

    Attributes:
        current_marker: The most recently encountered sync line marker.
    """

    def __init__(self) -> None:
        super().__init__()
        self.current_marker = Marker()

    def syncline_marker(self, children) -> None:
        """Updates the active sync line marker during AST transformation.

        Args:
            children: Child tokens or nodes of the sync line marker rule.
        """
        marker_line = children[0].line
        line_offset = int(children[0].value)
        if len(children) == 2:
            file = children[1].value.strip('"')
        else:
            file = self.current_marker.filename

        self.current_marker = Marker(
            line=marker_line, filename=file, offset=line_offset
        )
