# Python quick reference

A concise reference for Python 3. For depth, add the official docs folder as a documentation source.

## Core types
- `int` (arbitrary precision), `float`, `complex`, `bool` (`True`/`False`), `None`.
- `str` (immutable, Unicode), `bytes` (immutable), `bytearray` (mutable).
- `list` (mutable, ordered), `tuple` (immutable), `range`.
- `dict` (insertion-ordered since 3.7), `set`, `frozenset`.
- Check type with `isinstance(x, int)`. Convert: `int("3")`, `str(3)`, `float("1.5")`, `list(range(3))`.

## Strings
- f-strings: `f"{name} is {age} years"`, format spec `f"{x:.2f}"`, `f"{x:>10}"`, `f"{x:,}"`, debug `f"{x=}"`.
- Methods: `.strip() .split(",") .join(seq) .replace(a,b) .startswith() .endswith() .find() .lower() .upper() .format()`.
- Multiline with triple quotes `"""..."""`. Raw strings `r"\d+"` for regex.

## Control flow
- `if/elif/else`, `for x in seq:`, `while cond:`, `break`, `continue`, `else` on loops (runs if no break).
- `match x:` with `case 1:`, `case [a, b]:`, `case {"k": v}:`, `case _:` (Python 3.10+).
- Ternary: `a if cond else b`. Walrus: `if (n := len(s)) > 10:`.

## Functions
- `def f(a, b=1, *args, **kwargs):`. Keyword-only after `*`: `def f(a, *, b):`.
- Return a tuple to return multiple values: `return x, y` then `a, b = f()`.
- Lambdas: `sorted(xs, key=lambda x: x[1])`.
- Type hints (optional, not enforced): `def f(x: int) -> str:`.
- **Gotcha — mutable default**: never `def f(x=[])`; use `def f(x=None): x = x or []`.
- **Gotcha — late binding in closures/loops**: capture with a default arg `lambda i=i: i`.

## Comprehensions
- `[x*x for x in xs if x > 0]`, `{k: v for k, v in pairs}`, `{x for x in xs}`.
- Generators: `(x*x for x in xs)` — lazy, memory-efficient.

## Common standard library
- `pathlib`: `from pathlib import Path; Path("a/b.txt").read_text(); p.exists(); p.glob("*.py"); p.parent`.
- `os` / `sys`: `os.environ`, `os.path.join`, `sys.argv`, `sys.exit(1)`.
- `json`: `json.dumps(obj); json.loads(s); json.load(f); json.dump(obj, f)`.
- `re`: `re.search(pat, s); re.findall; re.sub(pat, repl, s); re.compile`.
- `collections`: `defaultdict(list)`, `Counter(xs)`, `deque`, `namedtuple`.
- `itertools`: `chain`, `product`, `combinations`, `groupby`, `count`, `islice`.
- `datetime`: `datetime.now()`, `timedelta(days=1)`, `.strftime("%Y-%m-%d")`.
- `subprocess`: `subprocess.run(["ls","-l"], capture_output=True, text=True, check=True)`.
- `dataclasses`: `@dataclass class P: x: int; y: int = 0`.

## Errors and resources
- `try: ... except ValueError as e: ... except (TypeError, KeyError): ... else: ... finally: ...`.
- Raise: `raise ValueError("msg")`. Re-raise: bare `raise`.
- Context managers: `with open("f") as fh: ...` closes automatically. Write your own with `__enter__`/`__exit__` or `@contextlib.contextmanager`.

## Classes
- `class C: def __init__(self, x): self.x = x`. Methods take `self`.
- `@property`, `@staticmethod`, `@classmethod`. `__repr__`, `__eq__`, `__len__`, `__iter__` dunder methods.
- Inheritance: `class D(C): def __init__(self): super().__init__()`.

## Tooling
- Virtual env: `python3 -m venv .venv && source .venv/bin/activate`.
- Install: `pip install name`; freeze: `pip freeze > requirements.txt`.
- Run module: `python3 -m module`. Format: `ruff format` / `black`. Lint: `ruff check`. Test: `pytest`.

## Common gotchas
- Integer division is `//`; `/` always gives a float.
- `is` tests identity, `==` tests equality — use `==` for values, `is None` for None.
- Lists are references: `b = a[:]` or `list(a)` to copy; `copy.deepcopy` for nested.
- `print(*xs, sep=", ")`. Unpack: `a, *rest = xs`. Swap: `a, b = b, a`.
