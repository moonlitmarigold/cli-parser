# cli-parser design

> Written on 2026-12-28 from the code, when cli-parser got its own repo. It describes what is built.

A command is a pydantic model. Each field says how it parses, and the fields parse in the order they are declared:

```python
class Connection(BaseParseModel):
    host: Annotated[str, SingleArg("l", "localhost", optional=True, default="127.0.0.1")]
    port: Annotated[int, SingleArg("p", "port")]

class Base(BaseParseModel):
    name: Annotated[str, Positional()]
    connection: Connection                    # a nested model parses itself
    debug: Annotated[bool, Flag("d", "debug")]

Base.parse_from_new_line("web -p 8080 -d")
```

- **The field is the spec.** The arg sits in the `Annotated` metadata, so there is no second mapping from names to args.
- **Args don't convert values.** They return words (or a bool for flags); `model_validate` turns `"8080"` into `8080`.
- **A pointer instead of consumed lists.** Every parse method takes `commands` and `pointer` and returns its value with
  the new pointer, so errors can point at the word: `a b >>c<< d`.
- **The order is fixed.** Flags aren't collected from anywhere in the command; `-d -p 8080` fails for the model above.
- **Only the root model rejects leftover words** (`UnknownArgs`); a nested one hands them to the next field.
- **`AnyArgs`** skips words up to the flag of the next field and doesn't keep them.
- **Frameworks subclass the args.** execflow adds hooks this way (`ExecflowBaseArg`, `ExecflowParseModel`).

## Gaps

- A `Flag` is required like any other arg: without `optional=True`, leaving out `-d` raises `ArgumentExpected`, although
  its docstring says it falls back to `default`.
- `Positional` can't be optional (TODO in `args.py`).
- `ListFlags` silently takes `default` for a value it doesn't accept, instead of raising.
- An optional arg without a default gives None, so its annotation has to allow None (`str | None`).
- `parse_from_new_line` splits on single spaces: quotes aren't understood.
- The help is only rendered; no arg such as `--help` calls it.
