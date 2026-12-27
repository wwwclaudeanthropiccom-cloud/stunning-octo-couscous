"""Evidence ledger primitives: provenance, claim status, and deterministic exports."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
import hashlib
import json
import math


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

    def __post_init__(self) -> None:
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("claim text must not be empty")
        if not isinstance(self.status, ClaimStatus):
            raise ValueError("status must be a ClaimStatus value")
        if self.confidence is not None:
            if isinstance(self.confidence, bool) or not math.isfinite(self.confidence):
                raise ValueError("confidence must be a finite number between 0 and 1")
            if not 0 <= self.confidence <= 1:
                raise ValueError("confidence must be between 0 and 1")
        if len(set(self.source_ids)) != len(self.source_ids):
            raise ValueError("source_ids must not contain duplicates")


class EvidenceLedger:
    """Auditable ledger. Source presence alone never upgrades a claim's status."""

    SCHEMA_VERSION = "1.1"

    def __init__(self) -> None:
        self.sources: dict[str, Source] = {}
        self.claims: list[Claim] = []

    @staticmethod
    def _canonical_json(payload: dict) -> str:
        return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)

    @classmethod
    def _id(cls, payload: dict) -> str:
        return hashlib.sha256(cls._canonical_json(payload).encode("utf-8")).hexdigest()[:16]

    def add_source(self, source: Source) -> str:
        if not source.title.strip() or not source.uri.strip():
            raise ValueError("source title and URI are required")
        source_id = self._id(asdict(source))
        self.sources[source_id] = source
        return source_id

    def add_claim(self, claim: Claim) -> None:
        missing = set(claim.source_ids) - self.sources.keys()
        if missing:
            raise ValueError(f"unknown source ids: {sorted(missing)}")
        self.claims.append(claim)

    def validate(self) -> list[str]:
        issues: list[str] = []
        for index, claim in enumerate(self.claims):
            if claim.status == ClaimStatus.SUPPORTED and not claim.source_ids:
                issues.append(f"claim[{index}] marked supported without a source")
            if claim.status == ClaimStatus.ASSUMPTION and claim.source_ids:
                issues.append(
                    f"claim[{index}] is an assumption but has source references; review classification"
                )
            missing = set(claim.source_ids) - self.sources.keys()
            if missing:
                issues.append(f"claim[{index}] references missing sources: {sorted(missing)}")
        return issues

    def export(self) -> dict:
        """Return a versioned snapshot with a stable digest of its substantive content."""
        sources = {key: asdict(value) for key, value in sorted(self.sources.items())}
        claims = [
            {**asdict(claim), "status": claim.status.value}
            for claim in self.claims
        ]
        substantive = {
            "schema_version": self.SCHEMA_VERSION,
            "sources": sources,
            "claims": claims,
        }
        digest = hashlib.sha256(self._canonical_json(substantive).encode("utf-8")).hexdigest()
        return {
            **substantive,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "content_sha256": digest,
            "validation_issues": self.validate(),
        }
