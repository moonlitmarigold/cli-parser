"""Parse command lines into annotated pydantic models.

.. include:: ../../README.md
"""

from .models import (
    AnyArgs,
    ArgumentExpected,
    BaseArg,
    BaseParseModel,
    Flag,
    ListFlags,
    NotEnoughArgs,
    NotFlag,
    ParseError,
    Positional,
    SingleArg,
    UnknownArgs,
)

# pdoc lists the names in this order
__all__ = [  # noqa: RUF022
    "BaseParseModel",
    "Positional",
    "SingleArg",
    "Flag",
    "NotFlag",
    "ListFlags",
    "AnyArgs",
    "BaseArg",
    "ParseError",
    "NotEnoughArgs",
    "ArgumentExpected",
    "UnknownArgs",
]
