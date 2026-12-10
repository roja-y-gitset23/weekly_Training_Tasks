from dataclasses import dataclass
from enum import Enum
from typing import Callable

class Risk(str, Enum):
    READ = "READ"      # runs automatically
    WRITE = "WRITE"    # runs, but user is notified
    SEND = "SEND"      # needs approval
    DELETE = "DELETE"  # needs approval

NEEDS_APPROVAL = {Risk.SEND, Risk.DELETE}

@dataclass
class Tool:
    name: str
    description: str
    risk: Risk
    params: dict          # {param_name: description}
    fn: Callable

REGISTRY: dict[str, Tool] = {}

def tool(name, description, risk, params):
    def deco(fn):
        REGISTRY[name] = Tool(name, description, risk, params, fn)
        return fn
    return deco

def describe_tools() -> str:
    lines = []
    for t in REGISTRY.values():
        ps = ", ".join(f"{k}: {v}" for k, v in t.params.items())
        lines.append(f"- {t.name} [{t.risk.value}] ({ps}) -> {t.description}")
    return "\n".join(lines)