from __future__ import annotations
from dataclasses import asdict, dataclass
from enum import Enum
import hashlib, json
from pathlib import Path
from typing import Iterable

class ClaimKind(str, Enum):
    FACT="fact"; INFERENCE="inference"; ASSUMPTION="assumption"; UNKNOWN="unknown"

@dataclass(frozen=True)
class Evidence:
    claim: str
    kind: ClaimKind
    source: str | None = None
    confidence: float | None = None
    notes: str = ""
    def __post_init__(self):
        if not self.claim.strip(): raise ValueError("claim must not be empty")
        if self.confidence is not None and not 0 <= self.confidence <= 1: raise ValueError("confidence must be between 0 and 1")
        if self.kind == ClaimKind.FACT and not self.source: raise ValueError("fact claims require a source")

class EvidenceLedger:
    def __init__(self): self._items: list[Evidence]=[]
    def add(self,item: Evidence): self._items.append(item)
    def extend(self,items: Iterable[Evidence]):
        for item in items: self.add(item)
    def items(self): return [asdict(x) for x in self._items]
    def digest(self): return hashlib.sha256(json.dumps(self.items(),sort_keys=True,separators=(",",":")).encode()).hexdigest()
    def save(self,path: str | Path): Path(path).write_text(json.dumps({"schema_version":1,"sha256":self.digest(),"evidence":self.items()},indent=2)+"\\n")
