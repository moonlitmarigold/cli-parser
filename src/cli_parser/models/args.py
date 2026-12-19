"""The args that parse values, flags and positionals from the command words."""

from .base import BaseArg
from wide_events import log_event, LogEvent
from dataclasses import dataclass
from typing import Any
from .errors import ArgumentExpected

@dataclass(frozen=True)
class SingleArg(BaseArg):
    """An arg given as `-short VALUE` or `--long VALUE`.

    Attributes:
        short: The flag name after `-`.
        long: The flag name after `--`.
        optional: If True, a missing flag gives `default` instead of raising `ArgumentExpected`.
        default: The value when an optional flag is missing.
    """

    short:str
    long:str

    optional:bool = False
    default:Any = None

    @log_event
    def is_match(self, commands: list, pointer: int = 0, safe:bool=False):
        """Returns whether the word at `pointer` is this arg's flag, with the pointer after it on a match.

        Raises:
            ArgumentExpected: If the flag isn't there and the arg isn't optional.
        """
        _next, new_pointer = self.get_next_command(commands, pointer)

        LogEvent.set(arg_matching={"arg_flag":_next, "short":self.short, "long":self.long}) # Mark the arg

        # Return true if either -short or --long
        if _next in (f"-{self.short}", f"--{self.long}"):
            return True, new_pointer

        LogEvent.set(optional=self.optional)
        if self.optional or safe:
            return False, pointer
        raise ArgumentExpected(commands, pointer, f"-{self.short}/--{self.long}")

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        """Returns the word after the flag, or `default` if an optional flag is missing, with the new pointer.

        Raises:
            ArgumentExpected: If the flag isn't there and the arg isn't optional.
            NotEnoughArgs: If no word follows the flag.
        """
        # get the is_match expression -> raise if the argument is not there
        is_match, pointer = self.is_match(commands, pointer)

        if is_match:
            arg, pointer = self.get_next_or_error(commands, pointer)
            return arg, pointer
        else:
            return self.default, pointer

    def value_help(self, name: str) -> str:
        """Returns the value placeholder the help shows after the flag, e.g. ` NAME`."""
        return f" {name.upper()}"

    def return_help(self, name: str) -> str:
        """Returns the usage, e.g. `-n, --name NAME`, in brackets and with the default if the arg is optional."""
        usage = f"-{self.short}, --{self.long}{self.value_help(name)}"
        if self.optional:
            return f"[{usage}] (default: {self.default!r})"
        return usage

@dataclass(frozen=True)
class Flag(SingleArg):
    """A flag without a value: True when it is given, else `default` (False)."""

    default:Any = False

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        """Returns True if the flag is given, else `default`, with the new pointer."""
        is_match, pointer = self.is_match(commands, pointer)

        return (True, pointer) if is_match else (self.default, pointer)

    def value_help(self, name: str) -> str:
        """Returns no value placeholder, since a flag takes no value."""
        return ""

@dataclass(frozen=True)
class NotFlag(Flag):
    """A flag that switches something off: False when it is given, else True."""

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        """Returns the negated `Flag` value, with the new pointer."""
        flag, pointer = super().parse_from_command(commands, pointer)
        return not flag, pointer


@dataclass(frozen=True)
class Positional(BaseArg):
    """An arg given as the next word, without a flag."""

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        """Returns the next word and the pointer after it.

        Raises:
            NotEnoughArgs: If there is no next word.
        """
        # TODO: Add optional parameter
        return self.get_next_or_error(commands, pointer)

    def return_help(self, name: str) -> str:
        """Returns the field name in upper case, e.g. `NAME`."""
        return name.upper()

@dataclass(frozen=True)
class ListFlags(SingleArg):
    """An arg whose value must be one of `possible_args`; any other value gives `default`.

    Attributes:
        possible_args: The values the arg accepts.
    """

    possible_args:tuple = ()

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        """Returns the value if it is one of `possible_args`, else `default`, with the new pointer."""
        inst, pointer = super().parse_from_command(commands, pointer)
        if inst in (self.default, *self.possible_args):
            return inst, pointer
        return self.default, pointer

    def value_help(self, name: str) -> str:
        """Returns the accepted values for the help, e.g. ` {dev|prod}`."""
        return " {" + "|".join(self.possible_args) + "}"