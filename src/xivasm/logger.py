"""Provides logging utilities and formatting helpers for xivasm."""

import logging
import pprint
import sys


def setup_logger(verbosity: int = 0) -> logging.Logger:
    """Configures and retrieves the main application logger.

    Initializes the `xivasm` logger if not already configured, setting
    the logging level and output format according to the verbosity level.

    Args:
        verbosity: Verbosity level (0 = WARNING, 1 = INFO, 2+ = DEBUG).
            Values >= 3 enable detailed line and module metadata in log
            output.

    Returns:
        The configured logger instance.
    """
    logger = logging.getLogger("xivasm")

    if logger.hasHandlers():
        return logger

    if verbosity == 1:
        level = logging.INFO
    elif verbosity >= 2:
        level = logging.DEBUG
    else:
        level = logging.WARNING
    logger.setLevel(level)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)

    if verbosity >= 3:
        formatter = logging.Formatter(
            "[%(levelname)s][%(filename)s@%(lineno)s] [%(module)s:%(funcName)s] %(message)s"
        )
    else:
        formatter = logging.Formatter("[%(levelname)s] %(message)s")
    handler.setFormatter(formatter)

    logger.addHandler(handler)
    return logger


def ppformat(obj: object) -> str:
    """Formats a python object into a pretty-printed object.

    Wraps ``pprint.pformat`` with standard indentation and width defaults
    for consistent log output.

    Args:
        obj: The object to pretty print.

    Returns:
        A formatted, human-readable string representation of the object.

    """
    return pprint.pformat(obj, indent=4, width=80, sort_dicts=False, compact=True)


logger = logging.getLogger("xivasm")
