from dataclasses import dataclass, fields
from pydantic import BaseModel
from typing import ClassVar
from wide_events import log_event, LogContext
from .errors import NotEnoughArgs

@dataclass(frozen=True)
class BaseArg:

    @staticmethod
    def get_next_command(commands: list, pointer: int = 0):
        if pointer > len(commands) - 1:
            return None, pointer
        return commands[pointer], pointer + 1

    @staticmethod
    def get_next_or_error(commands: list, pointer: int = 0):
        _next, pointer = BaseArg.get_next_command(commands, pointer)
        if _next is None:
            raise NotEnoughArgs(commands, pointer)
        return _next, pointer

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        raise NotImplementedError()

    def return_help(self):
        pass


class BaseParseModel(BaseModel):

    # FORM of input value:
    # name of variable: is the name it will be given to the underlying class
    # value: How the value is treated -> BaseModel, [Multi/Single]Arg
    # -> Annotated[ type, class ] to use correctly

    @staticmethod
    def return_cur_commands(commands, pointer):

        return commands[pointer:]

    @classmethod
    def parse_from_new_line(cls, line:str):
        return cls.parse_from_command(line.split(" "))[0]

    @classmethod
    @log_event
    def parse_from_command(cls, commands:list, pointer:int=0):

        LogContext.set(commands=cls.return_cur_commands(commands, pointer))
        LogContext.set(pointer=pointer)

        _kwargs = {}
        for name, info in cls.model_fields.items():

            parser = cls.return_field_type(info)
            instance, pointer = parser.parse_from_command(commands, pointer)
            # TODO: Add Error for too high pointer: Not enough args
            # TODO: Add Error for too low args: Too many args

            _kwargs[name] = instance
        return cls.model_validate(_kwargs), pointer

    @staticmethod
    def return_field_type(info):
        sub = info.annotation
        if isinstance(sub, type) and issubclass(sub, BaseParseModel):
            return sub  # nested model parses itself
        else:
            return next(m for m in info.metadata if hasattr(m, "parse_from_command"))

    def return_help(self):
        # For each argument:
        # 1. expected type
        # 2, Parse:
        #   1. Again a base model with args; 2. Another Base Arg with the properties in one line

        # Structure: dict
        # key: name of attribute, value: list of lists: one sub_list equals one line; elements in one line joined by " "
        pass

    def print_help(self):
        pass

