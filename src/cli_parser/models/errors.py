"""Errors raised while command words are parsed."""


class ParseError(Exception):
    """Base for the errors raised while command words are parsed.

    The message points at the word where parsing stopped::

        a b >>c<< d    # pointer 2
        a b c >><<     # pointer past the last word

    Attributes:
        commands: The command words.
        pointer: The index of the word where parsing stopped.
    """

    def __init__(self, commands: list, pointer: int, reason: str):
        self.commands = commands
        self.pointer = pointer
        super().__init__(f"{reason}: {self.mark(commands, pointer)}")

    @staticmethod
    def mark(commands: list, pointer: int) -> str:
        """Returns the command words joined by spaces, with the word at `pointer` wrapped in `>>` and `<<`."""
        words = [str(word) for word in commands]
        if pointer >= len(words):
            return " ".join([*words, ">><<"])
        words[pointer] = f">>{words[pointer]}<<"
        return " ".join(words)


class NotEnoughArgs(ParseError):
    """Raised when the command words run out before an arg got its value."""

    def __init__(self, commands: list, pointer: int = 0):
        super().__init__(commands, pointer, f"Expected another word at position {pointer}, but the command ends")


class ArgumentExpected(ParseError):
    """Raised when the next command word isn't the flag of a required arg.

    Args:
        expected: The flag the arg wanted, e.g. `-p/--port`; the message leaves it out if it is None.
    """

    def __init__(self, commands: list, pointer: int = 0, expected: str | None = None):
        flag = f" {expected}" if expected else ""
        found = repr(commands[pointer]) if pointer < len(commands) else "the end of the command"
        super().__init__(commands, pointer, f"Expected the flag{flag} at position {pointer}, got {found}")


class UnknownArgs(ParseError):
    """Raised when words are left over after the last field of the root model parsed."""

    def __init__(self, commands: list, pointer: int = 0):
        rest = " ".join(str(word) for word in commands[pointer:])
        super().__init__(commands, pointer, f"Unknown args from position {pointer} on: {rest!r}")
