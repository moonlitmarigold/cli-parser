from cli_parser import BaseParseModel, SingleArg, BaseArg
from cli_parser import Positional, Flag, NotFlag, ListFlags, AnyArgs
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

class AnyTestCase(BaseParseModel):

    any:Annotated[None, AnyArgs()]
    test:Annotated[str, SingleArg("t", "test")]

class AnyTestCase2(BaseParseModel):

    any:Annotated[None, AnyArgs()]

class AnyTestCase3(BaseParseModel):

    any:Annotated[None, AnyArgs()]
    test:Annotated[str, SingleArg("t", "test")]

class AnyTestCase4(BaseParseModel):

    any1:Annotated[None, AnyArgs()]
    any2:Annotated[None, AnyArgs()]
    any3: Annotated[None, AnyArgs()]
    value: Annotated[None, AnyTestCase2]

class AnyTestCase5(BaseParseModel):

    any: Annotated[None, AnyArgs()]
    inner: Annotated[None, AnyTestCase]

def test_any_arg():
    flags = ["a", "b", "c", "-t", "best"]
    nxt = SingleArg("t", "test")
    non = SingleArg("r", "test")

    assert AnyArgs().parse_from_command(flags, 0, nxt) == 3
    assert nxt.parse_from_command(flags, 3)[0] == "best"

    assert AnyArgs().parse_from_command(flags, 0, non) == 0
    assert AnyArgs().parse_from_command(flags, 0, Positional()) == 0

    assert AnyArgs().parse_from_command(flags, 0, None) == 0

def test_first_arg():
    # skips the AnyArgs field and lands on the SingleArg
    assert AnyTestCase.first_arg() == SingleArg("t", "test")
    # nothing but AnyArgs
    assert AnyTestCase2.first_arg() is None
    # three AnyArgs, then a nested model that holds only AnyArgs
    assert AnyTestCase4.first_arg() is None
    # the first real arg sits inside a nested model
    assert AnyTestCase5.first_arg() == SingleArg("t", "test")


def test_parse(settings):
    Base.parse_from_new_line("a b -p 8080 -d")

    # base parser models as arguments
    a = AnyTestCase.parse_from_new_line("a b c d e -t test")
    assert a.test == "test"

    # double any args
    a = AnyTestCase5.parse_from_new_line("a b c d e -t test")
    assert a.inner.test == "test"

    # only any args
    with pytest.raises(UnknownArgs):
        AnyTestCase4.parse_from_new_line("a b c d e -t test")

def test_arg_help():
    assert Positional().return_help("name") == "NAME"
    assert SingleArg("p", "port").return_help("port") == "-p, --port PORT"
    assert SingleArg("l", "localhost", optional=True, default="127.0.0.1").return_help("host") \
        == "[-l, --localhost HOST] (default: '127.0.0.1')"
    assert Flag("d", "debug", optional=True).return_help("debug") == "[-d, --debug] (default: False)"
    assert ListFlags("m", "mode", possible_args=("a", "b")).return_help("mode") == "-m, --mode {a|b}"
    assert AnyArgs().return_help("rest") == "[REST ...]"

def test_any_args_model_help():
    assert AnyTestCase.return_help() == [
        "[ANY ...]        NoneType",
        "-t, --test TEST  str",
    ]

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

def test_error_messages():
    with pytest.raises(NotEnoughArgs, match=r"^Expected another word at position 2, but the command ends: a b >><<$"):
        BaseArg.get_next_or_error(["a", "b"], 2)

    with pytest.raises(ArgumentExpected, match=r"^Expected the flag -p/--port at position 1, got 'b': a >>b<< c$"):
        SingleArg("p", "port").is_match(["a", "b", "c"], 1)

    with pytest.raises(ArgumentExpected, match=r"got the end of the command: a >><<$"):
        SingleArg("p", "port").is_match(["a"], 1)

    with pytest.raises(UnknownArgs, match=r"^Unknown args from position 2 on: 'c': a b >>c<<$") as error:
        Name.parse_from_command(["a", "b", "c"])
    assert (error.value.commands, error.value.pointer) == (["a", "b", "c"], 2)

def test_print_help(capsys):
    HelpBase.print_help()
    assert capsys.readouterr().out == "\n".join(HelpBase.return_help()) + "\n"

class EmptyTestCase(BaseParseModel):
    debug:Annotated[bool, SingleArg("d", "debug", optional=True, default=False)]

def test_empty_command():
    optional = SingleArg("d", "debug", optional=True)

    assert optional.parse_from_command([], 0)
    assert EmptyTestCase.parse_from_command([], 0)