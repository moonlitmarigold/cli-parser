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
    _default:Any = None

    @log_event
    def is_match(self, commands: list, pointer: int = 0):
        _next, new_pointer = self.get_next_command(commands, pointer)

        LogEvent.set(arg_matching={"arg_flag":_next, "short":self.short, "long":self.long}) # Mark the arg

        # Return true if either -short or --long
        if _next in (f"-{self.short}", f"--{self.long}"):
            return True, new_pointer

        LogEvent.set(optional=self.optional)
        if self.optional:
            return False, pointer
        raise ArgumentExpected(commands, pointer)

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        pass

@dataclass(frozen=True)
class Flag(SingleArg):

    _default = False

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        pass


@dataclass(frozen=True)
class Positional(BaseArg):

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        # TODO: Add optional parameter
        return self.get_next_or_error(commands, pointer)