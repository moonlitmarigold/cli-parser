

class ParseError(Exception):

    def __init__(self, commands: list, pointer: int, reason: str):
        self.commands = commands
        self.pointer = pointer
        super().__init__(f"{reason}: {self.mark(commands, pointer)}")

    @staticmethod
    def mark(commands: list, pointer: int) -> str:
        words = [str(word) for word in commands]
        if pointer >= len(words):
            return " ".join([*words, ">><<"])
        words[pointer] = f">>{words[pointer]}<<"
        return " ".join(words)


class NotEnoughArgs(ParseError):

    def __init__(self, commands: list, pointer: int = 0):
        super().__init__(commands, pointer, f"Expected another word at position {pointer}, but the command ends")


class ArgumentExpected(ParseError):

    def __init__(self, commands: list, pointer: int = 0, expected: str | None = None):
        flag = f" {expected}" if expected else ""
        found = repr(commands[pointer]) if pointer < len(commands) else "the end of the command"
        super().__init__(commands, pointer, f"Expected the flag{flag} at position {pointer}, got {found}")


class UnknownArgs(ParseError):

    def __init__(self, commands: list, pointer: int = 0):
        rest = " ".join(str(word) for word in commands[pointer:])
        super().__init__(commands, pointer, f"Unknown args from position {pointer} on: {rest!r}")
