"""Wrapper around GNU M4 using sh to provide preprocessing capabilities.

Uses the `sh` module which is specifically tied to unix OS. So, this
wrapper and subsequently this assembler can't be ran on windows.
However, it's not tested on WSL, so there might be a possibility it
can run inside WSL.
"""

import re
import shlex
from dataclasses import dataclass
from pathlib import Path

import sh

from xivasm.common import Config
from xivasm.logger import logger, ppformat

#: Pattern to match GNU M4 sync line markers in text.
SYNCLINE_PATTERN = re.compile(r'^#line (\d+)( "([^"]+)")?', re.MULTILINE)


@dataclass(frozen=True)
class Marker:
    """Stores the location of a GNU M4 sync line marker.

    Attributes:
        line: The line number of the marker in the expanded
              source.
        offset: The file line offset of the marker in the
              expanded source, relative to the original file.
        filename: The name of the file containing the marker.
              Defaults to "Unknown".
    """

    line: int = 0
    offset: int = 0
    filename: str = "Unknown"

    def __str__(self):
        return f"{self.filename}:{self.line}+{self.offset}"

    def __repr__(self):
        return self.__str__()


@dataclass(frozen=True)
class Origin:
    """Stores the true location inside the source file.

    Attributes:
        line: The original line number in the source file.
        column: The column number inside the source file.
        filename: The original file name.

    """

    line: int = 0
    column: int = 0
    filename: str = "Unknown"

    def __str__(self) -> str:
        return f"{self.filename}:{self.line}:{self.column}"

    def __repr__(self) -> str:
        return self.__str__()


class SyncLineMapper:
    """Creates a list of all the sync lines found in a string.

    Args:
        text: Input string containing sync line markers.

    Attributes:
        text: The raw input string being mapped.
        lines: A list of all the lines from the input text.
        line_map: A list of Marker objects representing the sync lines
            found in the text.
    """

    def __init__(self, text: str) -> None:
        self.text = text
        self.line_map: list[Marker] = []
        current_file = "Unknown"

        self.lines = self.text.splitlines()

        for idx, line in enumerate(self.lines, start=1):
            match = SYNCLINE_PATTERN.match(line)
            if match:
                if match.group(2):
                    filename = match.group(2).strip(' "')
                    offset = int(match.group(1))
                    current_file = filename
                    marker = Marker(line=idx, filename=filename, offset=offset)
                else:
                    offset = int(match.group(1))
                    marker = Marker(line=idx, filename=current_file, offset=offset)

                self.line_map.append(marker)

    def get_original_pos(self, line: int, column: int) -> Origin:
        """Converts absolute position inside a preprocessed text into relative position.

        This method converts the absolute position inside a GNU M4 expanded text into an
        absolute position. Essentially trying to reconstruct from which file the current
        line belongs to.

        Args:
            line: absolute line number inside the GNU M4 expanded text.
            column: absolute column number inside the GNU M4 expanded text.

        Returns:
            The reconstructed original file position if an active maker is found.
            Otherwise it simply returns an Origin object with the same line, and
            column.
        """
        active_marker = None

        for marker in self.line_map:
            if marker.line <= line:
                active_marker = marker
            else:
                break

        if not active_marker:
            return Origin(line=line, column=column, filename="Unknown")

        real_line = line - active_marker.line - 1 + active_marker.offset
        return Origin(line=real_line, column=column, filename=active_marker.filename)

    def get_context(self, origin: Origin) -> str:
        """Retrieves the source text line at the specified origin.

        Reads the line directly from the file referenced in the Origin object.

        Args:
            origin: The source file location to read from.

        Returns:
            The complete line of text from the source file.
        """
        raise NotImplementedError("get_context is not implemented yet")


class PreprocessorError(Exception):
    """Raised when an error occurs while setting up the preprocessor.

    When line, column and file are supplied the error msg is prefixed with
    `filename:line:column` otherwise `msg` is passed.

    Attributes:
        msg: The raw error message string.
        line: The line number where the error occurred.
        column: The column number where the error occurred.
        file: The file path where the error occurred.
    """

    def __init__(
        self,
        msg: str,
        line: int | None = None,
        column: int | None = None,
        file: str | None = None,
    ) -> None:
        self.msg = msg
        self.line = line
        self.column = column
        self.file = file

        if line is not None and column is not None and file is not None:
            super().__init__(f"{file}:{line}:{column}: {msg}")
        else:
            super().__init__(msg)


class PreprocessingError(PreprocessorError):
    """Raised when GNU M4 encounters an error during processing."""


class Preprocessor:
    """Wrapper around the GNU M4 macro preprocessor.

    Args:
        config: Global configuration object containing preprocessor macros.
            include paths, and macros library locations.

    Raises:
        PreprocessorError: If the macros library is missing or if GNU M4 is
            not installed on the system.

    """

    def __init__(self, config: Config) -> None:
        self._config = config
        self._baked_args = [
            "-P",  # Prefix GNU M4 builtin commands
            # Disable execution of system commands, refer to man m4 for more info.
            "-Um4_syscmd",
            "-Um4_esyscmd",
        ]
        include_args = self.build_includes_args(self._config.preprocessor_includes)
        macros_args = self.build_macros_args(self._config.preprocessor_macros)
        self._baked_args.extend(include_args)
        self._baked_args.extend(macros_args)

        if self._config.preprocessor_macrolib is not None:
            self._validate_paths(self._config.preprocessor_macrolib)
            self._baked_args.append(self._config.preprocessor_macrolib)
        else:
            raise PreprocessorError("Missing macros library.")

        self._baked_args.append("-s")  # enable sync line markers

        try:
            self._command: sh.Command = sh.m4.bake(*self._baked_args)
        except sh.CommandNotFound as e:
            raise PreprocessorError(
                "Could not find GNU M4 executable failed to initialize preprocessor."
            ) from e

    @staticmethod
    def get_version() -> str | None:
        """Gets the version string of the installed GNU M4 executable.

        Returns:
            The version string (e.g "1.4.x"), or None if GNU M4 is not
            installed.

        """
        try:
            version_string = sh.m4("--version")
            version = version_string.split("\n")[0].rpartition(" ")[-1]
            return version
        except sh.CommandNotFound:
            return None

    @staticmethod
    def _validate_paths(*paths: str):
        """Validates that all the provided file or directory paths exist.

        Raises:
            PreprocessorError: If any path does not exists on disk.
        """
        for path in paths:
            if not Path(path).exists():
                raise PreprocessorError(f"path or file '{path}' does not exist")

    @staticmethod
    def build_macros_args(macros: list[str]) -> list[str]:
        """Creates GNU M4 `-D` command-line flag arguments.

        Args:
            macros: Macros definitions to pass to M4.

        Returns:
            A list of formatted `-D` argument strings.
        """
        return [f"-D{macro}" for macro in macros]

    @staticmethod
    def build_includes_args(includes: list[str]) -> list[str]:
        """Creates GNU M4 `-I` command-line include directory arguments.

        Args:
            includes: Include paths to pass to M4.

        Returns:
            A list of formatted `-I` argument strings.
        """
        return [f"-I{path}" for path in includes]

    def process(
        self,
        file: str,
        includes: list[str] | None = None,
        macros: list[str] | None = None,
    ) -> SyncLineMapper:
        """Process the give file using the preconfigured GNU M4 command.

        Args:
            file: Path to the input file to preprocess.
            includes: Optional list of additional include paths for this run.
            macros: Optional list of additional macro definitions for this run.


        Returns:
            A SyncLineMapper instance containing the preprocessed output and line
            mappings.

        Raises:
            PreprocessorError: If the input file does not exist.
            PreprocessingError: If GNU M4 encounters an error during execution.
        """
        self._validate_paths(file)

        runtime_include_args = self.build_includes_args(includes) if includes else []
        runtime_macro_args = self.build_macros_args(macros) if macros else []

        logger.debug(
            "Running Subprocess:\nBaked Command:\n%s\nFile: %s\nRuntime Macros: %s\nRuntime Includes: %s",
            ppformat(shlex.split(str(self._command))),
            file,
            ppformat(runtime_macro_args),
            ppformat(runtime_include_args),
        )

        try:
            processed_data = self._command(
                *runtime_include_args, *runtime_macro_args, file
            )
            return SyncLineMapper(processed_data)
        except sh.ErrorReturnCode as e:
            raise PreprocessingError(
                f"error while processing '{file}'\n{e.stderr.decode()}"
            ) from e
