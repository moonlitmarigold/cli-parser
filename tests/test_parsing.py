from cli_parser import BaseParseModel, SingleArg, BaseArg
from cli_parser import Positional, Flag
from cli_parser import NotEnoughArgs, ArgumentExpected
from typing import Annotated
import pytest
from wide_events import Settings

class Name(BaseParseModel):
    name1: Annotated[str, Positional()]
    name2: Annotated[str, Positional()]

class Connection(BaseParseModel):

    host: Annotated[str, SingleArg("l", "localhost")] = "127.0.0.1"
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

def test_positional(settings):
    t = TestPositional.parse_from_new_line("a")

    assert t.single
    assert isinstance(t.single, str)
    assert t.single == "a"

def test_parse(settings):
    pass
    #Base.parse_from_new_line("a b -p 8080 -d")

