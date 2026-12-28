"""The base arg and the base parse model that command models subclass."""

from dataclasses import dataclass, fields
from pydantic import BaseModel
from typing import ClassVar, get_args
from wide_events import log_event, LogContext
from wide_events.debug import debug
from .errors import NotEnoughArgs, UnknownArgs
from copy import copy

@dataclass(frozen=True)
class BaseArg:
    """Base for the args that parse one field's value from the command words.

    An arg is the metadata of an `Annotated` field and reads `commands` from `pointer` on. Every method returns
    the new pointer with its value, so the caller goes on from there.
    """

    @staticmethod
    def get_next_command(commands: list, pointer: int = 0):
        """Returns the word at `pointer` and the pointer after it, or `(None, pointer)` past the end."""
        if pointer > len(commands) - 1:
            return None, pointer
        return commands[pointer], pointer + 1

    @staticmethod
    def get_next_or_error(commands: list, pointer: int = 0):
        """Returns the word at `pointer` and the pointer after it.

        Raises:
            NotEnoughArgs: If `pointer` is past the last word.
        """
        _next, pointer = BaseArg.get_next_command(commands, pointer)
        if _next is None:
            raise NotEnoughArgs(commands, pointer)
        return _next, pointer

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0):
        """Returns the parsed value and the new pointer. Subclasses must override it."""
        raise NotImplementedError()

    def return_help(self, name: str) -> str:
        """Returns the usage of the arg for the field `name`. Subclasses must override it."""
        raise NotImplementedError()

@dataclass(frozen=True)
class AnyArgs(BaseArg):
    """An arg that skips every word up to the flag of the next field.

    The words it skips are not kept; the field's value is None::

        any: Annotated[None, AnyArgs()]
        test: Annotated[str, SingleArg("t", "test")]

        a b c -t best  ->  any skips "a b c", test parses "-t best"
    """

    @staticmethod
    def is_any_args(parser):
        """Returns whether `parser` is an `AnyArgs`."""
        return isinstance(parser, AnyArgs)

    @log_event
    def parse_from_command(self, commands: list, pointer: int = 0, nxt:BaseArg = None):
        """Returns the pointer at the first word `nxt` matches, or `pointer` if nothing matches.

        Args:
            nxt: The parser of the next field. Without an `is_match` method (or if it is None) nothing is skipped.
        """
        if nxt is None:
            return pointer

        is_match_parser = hasattr(nxt, "is_match")

        if is_match_parser:
            match = getattr(nxt, "is_match")
            new_pointer = copy(pointer)

            while not match(commands, new_pointer, True)[0]:
                new_pointer += 1
                LogContext.set(match=[(not match(commands, new_pointer, True)[0], new_pointer)], append_lists=True)
                if new_pointer >= len(commands):
                    return pointer
            return new_pointer
        return pointer

    def return_help(self, name: str) -> str:
        """Returns the field name in upper case, as optional and repeatable, e.g. `[NAME ...]`."""
        return f"[{name.upper()} ...]"


class BaseParseModel(BaseModel):
    """A command whose fields parse from the command words, in declaration order.

    Each field name is the keyword its value is passed as; the annotation says how it parses::

        name: NestedModel                     # a BaseParseModel parses itself
        name: Annotated[type, SingleArg()]    # or another BaseArg subclass
    """

    @staticmethod
    def return_cur_commands(commands, pointer):
        """Returns the command words from `pointer` on."""
        return commands[pointer:]

    @classmethod
    def parse_from_new_line(cls, line:str):
        """Returns the model parsed from `line`, split on spaces."""
        return cls.parse_from_command(line.split(" "))[0]

    @classmethod
    @log_event
    def parse_from_command(cls, commands:list, pointer:int=0, root:bool=True):
        """Returns the model parsed from `commands` at `pointer`, and the pointer after its last field.

        The fields parse in declaration order, each from where the one before stopped.
        """
        LogContext.set(commands=cls.return_cur_commands(commands, pointer))
        LogContext.set(pointer=pointer)

        _kwargs = {}
        items = list(cls.model_fields.values())
        for i, (name, info) in enumerate(cls.model_fields.items()):

            parser = cls.return_field_type(info)
            if cls.is_base_model(parser):
                instance, pointer = parser.parse_from_command(commands, pointer, False)
            elif AnyArgs.is_any_args(parser):
                nxt = cls.return_field_type(items[i + 1]) if i + 1 < len(items) else None
                if nxt and cls.is_base_model(nxt):
                    nxt = nxt.first_arg()
                instance, pointer = None, parser.parse_from_command(commands, pointer, nxt)
            else:
                instance, pointer = parser.parse_from_command(commands, pointer,)

            _kwargs[name] = instance

        if root and pointer < len(commands):
            raise UnknownArgs(commands, pointer)
        return cls.model_validate(_kwargs), pointer

    @staticmethod
    def is_base_model(parser):
        """Returns whether `parser` is a `BaseParseModel` subclass, i.e. a nested model."""
        return isinstance(parser, type) and issubclass(parser, BaseParseModel)

    @staticmethod
    def return_field_type(info):
        """Returns the parser of a field: the nested model class itself, or the arg in its `Annotated` metadata."""
        sub = info.annotation
        if isinstance(sub, type) and issubclass(sub, BaseParseModel):
            return sub  # nested model parses itself
        else:
            return next(m for m in info.metadata if hasattr(m, "parse_from_command"))

    @classmethod
    def help_rows(cls, indent: int = 0) -> list[tuple[str, str]]:
        """Returns one `(usage, type info)` row per field; a nested model's rows are indented under its name.

        Shape::

            [("-n, --name NAME", "str  description"), ("nested:", ""), ("  POSITIONAL", "str"), ...]
        """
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
        """Returns `annotation` as the help shows it: a plain class by its name, anything else by its repr."""
        if isinstance(annotation, type) and not get_args(annotation):
            return annotation.__name__
        return repr(annotation)

    @classmethod
    def return_help(cls) -> list[str]:
        """Returns the help lines, with the usage column padded to the widest usage."""
        rows = cls.help_rows()
        width = max(len(usage) for usage, _ in rows)
        return [f"{usage:<{width}}  {type_info}".rstrip() for usage, type_info in rows]

    @classmethod
    def print_help(cls):
        """Prints the lines from `return_help()`."""
        print("\n".join(cls.return_help()))

    @classmethod
    def first_arg(cls):
        """Returns the first parser that isn't `AnyArgs`, looking inside nested models, or None if there is none."""
        for info in cls.model_fields.values():
            parser = cls.return_field_type(info)
            if cls.is_base_model(parser):
                parser = parser.first_arg()  # None if the nested model holds only AnyArgs
            if parser is not None and not AnyArgs.is_any_args(parser):
                return parser
        return None

