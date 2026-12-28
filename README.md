# cli-parser

Parse command lines into nested, validated [pydantic](https://docs.pydantic.dev) models.

A command is a class. Each field says how it is read from the command line, and pydantic checks and converts the value.

```python
from typing import Annotated

from cli_parser import BaseParseModel, Flag, Positional, SingleArg


class Connection(BaseParseModel):
    host: Annotated[str, SingleArg("l", "localhost", optional=True, default="127.0.0.1")]
    port: Annotated[int, SingleArg("p", "port")]


class Serve(BaseParseModel):
    name: Annotated[str, Positional()]
    connection: Connection  # a nested model parses itself
    debug: Annotated[bool, Flag("d", "debug", optional=True)]


command = Serve.parse_from_new_line("web -p 8080 -d")

command.name             # 'web'
command.connection.host  # '127.0.0.1'
command.connection.port  # 8080, as an int
command.debug            # True
```

## Installation

cli-parser needs Python 3.13 or newer.

```bash
uv add git+https://github.com/moonlitmarigold/cli-parser
```

## Choosing an arg

Put one of these in the `Annotated` metadata of a field:

| Arg | Reads | Value |
| --- | --- | --- |
| `Positional()` | `web` | the next word |
| `SingleArg("p", "port")` | `-p 8080` or `--port 8080` | the word after the flag |
| `Flag("d", "debug", optional=True)` | `-d` or `--debug` | `True` if given, else `False` |
| `NotFlag("q", "quiet", optional=True)` | `-q` or `--quiet` | `False` if given, else `True` |
| `ListFlags("m", "mode", possible_args=("dev", "prod"))` | `-m dev` | the word, if it is one of `possible_args`, else `default` |
| `AnyArgs()` | any words up to the flag of the next field | `None`; the words are skipped |

To group fields, use another `BaseParseModel` as the type of a field, like `connection` above.

## Parsing

- `parse_from_new_line(line)` splits a string on spaces and returns the model.
- `parse_from_command(words)` takes a list of words and returns the model and the position after its last word.

To parse the arguments of a script, pass it `sys.argv`:

```python
import sys

command, _ = Serve.parse_from_command(sys.argv[1:])
```

## Help

`Serve.print_help()` prints the usage and type of every field:

```text
NAME                                             str
connection:
  [-l, --localhost HOST] (default: '127.0.0.1')  str
  -p, --port PORT                                int
[-d, --debug] (default: False)                   bool
```

Add `Field(description="...")` to the `Annotated` metadata to show a description after the type.

## Errors

Parsing errors are subclasses of `ParseError`, and their message marks the word where parsing stopped:

```text
Expected the flag -p/--port at position 1, got '-d': web >>-d<< -p 8080
```

| Error | Raised when |
| --- | --- |
| `NotEnoughArgs` | the command ends before an arg got its value |
| `ArgumentExpected` | the flag of a required arg is missing |
| `UnknownArgs` | words are left over after the last field |

A value of the wrong type, such as `-p abc`, raises pydantic's `ValidationError`.

## Good to know

- **Order matters.** Fields are read in the order they are declared, so `web -d -p 8080` fails for `Serve`.
- **Flags are required by default.** Pass `optional=True` to make one optional.
- **Optional args without a default give `None`,** so annotate them as `str | None`.
- **Quotes aren't understood** by `parse_from_new_line`. For quoted values, pass `shlex.split(line)` to
  `parse_from_command`.
- **There is no built-in `--help` flag.** Call `print_help()` yourself.

## Development

```bash
uv run pytest                                                # run the tests
uv run --group docs pdoc -d google cli_parser                # preview the docs with live reload
uv run --group docs pdoc -d google -o site cli_parser        # build the docs into site/
```

## License

GPL-3.0, see [LICENSE](LICENSE).
