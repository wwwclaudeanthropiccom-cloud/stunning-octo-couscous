"""Evidence ledger primitives: provenance, claim status, and deterministic exports."""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
import hashlib, json

class ClaimStatus(str, Enum):
    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    UNVERIFIED = "unverified"
    ASSUMPTION = "assumption"

@dataclass(frozen=True)
class Source:
    title: str
    uri: str
    publisher: str = ""
    published_at: str | None = None
    accessed_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    source_type: str = "web"

@dataclass(frozen=True)
class Claim:
    text: str
    status: ClaimStatus = ClaimStatus.UNVERIFIED
    source_ids: tuple[str, ...] = ()
    confidence: float | None = None
    notes: str = ""
    def __post_init__(self):
        if not self.text.strip(): raise ValueError("claim text must not be empty")
        if self.confidence is not None and not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")

class EvidenceLedger:
    """Auditable ledger. Source presence alone never upgrades a claim's status."""
    def __init__(self):
        self.sources: dict[str, Source] = {}
        self.claims: list[Claim] = []
    @staticmethod
    def _id(payload: dict) -> str:
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]
    def add_source(self, source: Source) -> str:
        if not source.title.strip() or not source.uri.strip():
            raise ValueError("source title and URI are required")
        sid = self._id(asdict(source)); self.sources[sid] = source; return sid
    def add_claim(self, claim: Claim) -> None:
        missing = set(claim.source_ids) - self.sources.keys()
        if missing: raise ValueError(f"unknown source ids: {sorted(missing)}")
        self.claims.append(claim)
    def validate(self) -> list[str]:
        issues = []
        for i, claim in enumerate(self.claims):
            if claim.status == ClaimStatus.SUPPORTED and not claim.source_ids:
                issues.append(f"claim[{i}] marked supported without a source")
            if claim.status == ClaimStatus.ASSUMPTION and claim.source_ids:
                issues.append(f"claim[{i}] is an assumption but has source references; review classification")
        return issues
    def export(self) -> dict:
        return {"schema_version":"1.0","generated_at":datetime.now(timezone.utc).isoformat(),
                "sources":{k:asdict(v) for k,v in sorted(self.sources.items())},
                "claims":[{**asdict(c),"status":c.status.value} for c in self.claims],
                "validation_issues":self.validate()}
