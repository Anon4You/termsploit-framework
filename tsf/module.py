from dataclasses import dataclass, field
from typing import Callable, Optional

OPTION_TYPES = {"text", "int", "float", "bool", "port", "path", "enum"}


@dataclass
class Opt:
    name: str
    desc: str
    required: bool = False
    default: str = ""
    type: str = "text"
    choices: list = field(default_factory=list)

    def __post_init__(self):
        self.name = self.name.upper()
        if self.type not in OPTION_TYPES:
            raise ValueError(f"bad option type '{self.type}' for {self.name}")


@dataclass
class Module:
    path: str
    name: str
    description: str
    options: list
    run: Callable[[dict], int]
    authors: list = field(default_factory=lambda: ["Anon4You"])
    references: list = field(default_factory=list)
    check: Optional[Callable[[dict], int]] = None

    @property
    def type(self):
        return self.path.split("/", 1)[0]

    @property
    def short(self):
        return self.path.split("/", 1)[1] if "/" in self.path else self.path

    def option(self, name):
        name = name.upper()
        for opt in self.options:
            if opt.name == name:
                return opt
        return None


MODULES: dict = {}


def module(path, name, description, options, authors=None, references=None, check=None):
    def decorator(fn):
        key = path.strip("/").lower()
        MODULES[key] = Module(
            path=key,
            name=name,
            description=description,
            options=list(options),
            run=fn,
            authors=authors or ["Anon4You"],
            references=references or [],
            check=check,
        )
        return fn

    return decorator


def types():
    return sorted({p.split("/", 1)[0] for p in MODULES})


def find(term):
    term = term.strip().strip("/").lower()
    if term in MODULES:
        return [MODULES[term]]
    return [m for m in MODULES.values() if term in m.path or term in m.name.lower()]
