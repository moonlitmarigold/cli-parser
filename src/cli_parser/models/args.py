from .base import BaseArg
from wide_events import log_event, LogEvent
from dataclasses import dataclass
from typing import Any
from .errors import ArgumentExpected

@dataclass(frozen=True)
class SingleArg(BaseArg):

    short:str
    long:str

    optional:bool = False
    default:Any = None

    @log_event
    def is_match(self, commands: list, pointer: int = 0, safe:bool=False):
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
        # get the is_match expression -> raise if the argument is not there
        is_match, pointer = self.is_match(commands, pointer)

        if is_match:
            arg, pointer = self.get_next_or_error(commands, pointer)
            return arg, pointer
        else:
            return self.default, pointer

    def value_help(self, name: str) -> str:
        return f" {name.upper()}"

    def return_help(self, name: str) -> str:
        usage = f"-{self.short}, --{self.long}{self.value_help(name)}"
        if self.optional:
            return f"[{usage}] (default: {self.default!r})"
        return usage

@dataclass(frozen=True)
class Flag(SingleArg):

    default:Any = False

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        is_match, pointer = self.is_match(commands, pointer)

        return (True, pointer) if is_match else (self.default, pointer)

    def value_help(self, name: str) -> str:
        return ""

@dataclass(frozen=True)
class NotFlag(Flag):

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        flag, pointer = super().parse_from_command(commands, pointer)
        return not flag, pointer


@dataclass(frozen=True)
class Positional(BaseArg):

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        # TODO: Add optional parameter
        return self.get_next_or_error(commands, pointer)

    def return_help(self, name: str) -> str:
        return name.upper()

@dataclass(frozen=True)
class ListFlags(SingleArg):

    possible_args:tuple = ()

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        inst, pointer = super().parse_from_command(commands, pointer)
        if inst in (self.default, *self.possible_args):
            return inst, pointer
        return self.default, pointer

    def value_help(self, name: str) -> str:
        return " {" + "|".join(self.possible_args) + "}"