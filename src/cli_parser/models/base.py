from dataclasses import dataclass, fields
from pydantic import BaseModel
from typing import ClassVar, get_args
from wide_events import log_event, LogContext
from .errors import NotEnoughArgs, UnknownArgs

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

    def return_help(self, name: str) -> str:
        raise NotImplementedError()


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
    def parse_from_command(cls, commands:list, pointer:int=0, root:bool=True):

        LogContext.set(commands=cls.return_cur_commands(commands, pointer))
        LogContext.set(pointer=pointer)

        _kwargs = {}
        for name, info in cls.model_fields.items():

            parser = cls.return_field_type(info)
            if cls.is_base_model(parser):
                instance, pointer = parser.parse_from_command(commands, pointer, False)
            else:
                instance, pointer = parser.parse_from_command(commands, pointer,)

            _kwargs[name] = instance

        if root and pointer < len(commands):
            raise UnknownArgs(commands, pointer)
        return cls.model_validate(_kwargs), pointer

    @staticmethod
    def is_base_model(parser):
        return isinstance(parser, type) and issubclass(parser, BaseParseModel)

    @staticmethod
    def return_field_type(info):
        sub = info.annotation
        if isinstance(sub, type) and issubclass(sub, BaseParseModel):
            return sub  # nested model parses itself
        else:
            return next(m for m in info.metadata if hasattr(m, "parse_from_command"))

    @classmethod
    def help_rows(cls, indent: int = 0) -> list[tuple[str, str]]:
        rows, pad = [], "  " * indent
        for name, info in cls.model_fields.items():
            parser = cls.return_field_type(info)
            if isinstance(parser, type):  # nested model
                rows += [(f"{pad}{name}:", ""), *parser.help_rows(indent + 1)]
                continue
            description = f"  {info.description}" if info.description else ""
            rows.append((f"{pad}{parser.return_help(name)}", f"{cls.type_name(info.annotation)}{description}"))
        return rows

    @staticmethod
    def type_name(annotation) -> str:
        if isinstance(annotation, type) and not get_args(annotation):
            return annotation.__name__
        return repr(annotation)

    @classmethod
    def return_help(cls) -> list[str]:
        rows = cls.help_rows()
        width = max(len(usage) for usage, _ in rows)
        return [f"{usage:<{width}}  {type_info}".rstrip() for usage, type_info in rows]

    @classmethod
    def print_help(cls):
        print("\n".join(cls.return_help()))


