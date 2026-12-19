from cli_parser import BaseParseModel, SingleArg, BaseArg
from cli_parser import Positional, Flag, NotFlag, ListFlags
from cli_parser import NotEnoughArgs, ArgumentExpected, UnknownArgs
from typing import Annotated
from pydantic import Field
import pytest
from wide_events import Settings

class Name(BaseParseModel):
    name1: Annotated[str, Positional()]
    name2: Annotated[str, Positional()]

class Connection(BaseParseModel):

    host: Annotated[str, SingleArg("l", "localhost", optional=True, default="127.0.0.1")]
    port: Annotated[int, SingleArg("p", "port")]

class Base(BaseParseModel):
    name: Name                                   # nested: found from the type
    connection: Connection
    debug: Annotated[bool, Flag("d", "debug")]

@pytest.fixture()
def settings():
    Settings(debug_events=True).apply()

class TestPositional(BaseParseModel):
    single: Annotated[str, Positional()]

def test_base_arg_index_logic():
    sample_commands = ['a', 'b', 'c', 'd']

    assert BaseArg.get_next_command(sample_commands, 2)[0] is not None
    assert BaseArg.get_next_command(sample_commands, 1)[0] is not None
    assert BaseArg.get_next_command(sample_commands, 4)[0] is None

    assert BaseArg.get_next_or_error(sample_commands, 2)[0] is not None
    assert BaseArg.get_next_or_error(sample_commands, 1)[0] is not None

    assert BaseArg.get_next_command(['1'], 0)[0]

    with pytest.raises(NotEnoughArgs):
        BaseArg.get_next_or_error(sample_commands, 44)

def test_match():
    sample_commands = ['a', 'b', 'c', 'd']
    flags = ["-a", "test", "--b", "test2", "-d"]
    optional = SingleArg("a", "b", optional=True)
    non_optional = SingleArg("a", "b", optional=False)

    assert optional.is_match(sample_commands, 0) == (False, 0)
    with pytest.raises(ArgumentExpected):
        non_optional.is_match(sample_commands, 0)

    assert optional.is_match(flags, 0) == (True, 1)  # "-a"
    assert optional.is_match(flags, 2) == (True, 3)  # "--b"
    assert optional.is_match(flags, 4) == (False, 4)  # "-d" doesn't match
    with pytest.raises(ArgumentExpected):
        non_optional.is_match(flags, 4)

def test_single_arg():
    optional = SingleArg("a", "arg", optional=True, default=True)
    non_optional = SingleArg("b", "bool", optional=False)

    flags = ["-a", "arg", "--arg", "arg", "--bool", "arg"]

    assert optional.parse_from_command(flags, 0) == ("arg", 2)
    assert optional.parse_from_command(flags, 2) == ("arg", 4)
    assert optional.parse_from_command(flags, 4) == (True, 4)

    assert non_optional.parse_from_command(flags, 4) == ("arg", 6)
    with pytest.raises(ArgumentExpected):
        non_optional.parse_from_command(flags, 5)

def test_flag():
    optional = Flag("a", "arg", optional=True)
    non_optional = Flag("b", "bool", optional=False)

    flags = ['--arg', "--bool", "--no"]
    assert optional.default == False
    assert optional.parse_from_command(flags, 0) == (True, 1)
    assert optional.parse_from_command(flags, 1) == (False, 1)

    optional = Flag("a", "arg", optional=True, default=True)

    assert optional.parse_from_command(flags, 1) == (True, 1)

    with pytest.raises(ArgumentExpected):
        non_optional.parse_from_command(flags, 2)

def test_not_flag():
    optional = NotFlag("a", "arg", optional=True)

    flags = ['--arg', "--bool", "--no"]

    assert optional.parse_from_command(flags, 0) == (False, 1)
    assert optional.parse_from_command(flags, 1) == (True, 1)

def test_list_flags():
    flags = ["-l", "a", "b", "--list", "d", "d"]
    list_flags = ListFlags("l", "list", possible_args=("a", "c"), default=None, optional=True)

    assert list_flags.parse_from_command(flags, 0) == ("a", 2)
    assert list_flags.parse_from_command(flags, 1) == (None, 1)

    assert list_flags.parse_from_command(flags, 3) == (None, 5)


def test_positional(settings):
    t = TestPositional.parse_from_new_line("a")

    assert t.single
    assert isinstance(t.single, str)
    assert t.single == "a"

def test_parse(settings):
    Base.parse_from_new_line("a b -p 8080 -d")

def test_arg_help():
    assert Positional().return_help("name") == "NAME"
    assert SingleArg("p", "port").return_help("port") == "-p, --port PORT"
    assert SingleArg("l", "localhost", optional=True, default="127.0.0.1").return_help("host") \
        == "[-l, --localhost HOST] (default: '127.0.0.1')"
    assert Flag("d", "debug", optional=True).return_help("debug") == "[-d, --debug] (default: False)"
    assert ListFlags("m", "mode", possible_args=("a", "b")).return_help("mode") == "-m, --mode {a|b}"

class HelpConnection(BaseParseModel):
    host: Annotated[str, SingleArg("l", "localhost", optional=True, default="127.0.0.1")]
    port: Annotated[int, SingleArg("p", "port"), Field(description="port to connect to")]

class HelpBase(BaseParseModel):
    name: Annotated[str, Positional()]
    connection: HelpConnection
    mode: Annotated[str | None, ListFlags("m", "mode", possible_args=("a", "b"), optional=True)]

def test_model_help():
    assert HelpBase.return_help() == [
        "NAME                                             str",
        "connection:",
        "  [-l, --localhost HOST] (default: '127.0.0.1')  str",
        "  -p, --port PORT                                int  port to connect to",
        "[-m, --mode {a|b}] (default: None)               str | None",
    ]

def test_unknown_args():
    with pytest.raises(UnknownArgs):
        Name.parse_from_command(["a", "b", "c"])


def test_print_help(capsys):
    HelpBase.print_help()
    assert capsys.readouterr().out == "\n".join(HelpBase.return_help()) + "\n"
