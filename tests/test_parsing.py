from cli_parser import BaseParseModel, SingleArg
from cli_parser import Positional, Flag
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

def test_positional(settings):
    t = TestPositional.parse_from_new_line("a")

    assert t.single
    assert isinstance(t.single, str)
    assert t.single == "a"

def test_parse(settings):
    pass
    #Base.parse_from_new_line("a b -p 8080 -d")

