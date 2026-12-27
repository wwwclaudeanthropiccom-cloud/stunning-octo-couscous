"""OpenMinion-backed language-model brain for Atlas."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable

DEFAULT_INSTRUCTIONS = """You are the language-model reasoning backend for Atlas.
Be accurate and candid. Separate documented facts, allegations, inference, and
unknowns. Never invent citations, measurements, experiments, access, or actions.
Do not treat generated answers as independent evidence. Avoid unsupported
accusations and respect privacy. Do not claim consciousness or subjective
experience. You have no tools in this integration: do not claim to have browsed,
scanned, executed code, contacted anyone, or changed files. Recommend lawful,
authorized, non-destructive work only."""

@dataclass(frozen=True)
class BrainResult:
    """Minimal, serializable output from one OpenMinion turn."""
    text: str
    session_id: str | None
    run_id: str | None
    backend: str = "openminion"
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

class OpenMinionBrain:
    """Narrow adapter around OpenMinion's supported Agent facade.

    tools=[] explicitly exposes no model-callable tools. Provider credentials
    and model configuration remain in OpenMinion's own config.
    """
    def __init__(self, *, config_path: str | None = None, agent_id: str | None = None,
                 session_id: str = "atlas-openminion-brain",
                 instructions: str = DEFAULT_INSTRUCTIONS, timeout_seconds: float = 120.0,
                 agent_factory: Callable[..., Any] | None = None) -> None:
        if not session_id.strip(): raise ValueError("session_id must not be empty")
        if not instructions.strip(): raise ValueError("instructions must not be empty")
        if not 1.0 <= timeout_seconds <= 600.0:
            raise ValueError("timeout_seconds must be between 1 and 600")
        self.config_path = str(Path(config_path).expanduser()) if config_path else None
        self.agent_id, self.session_id = agent_id, session_id.strip()
        self.instructions, self.timeout_seconds = instructions, timeout_seconds
        self._agent_factory = agent_factory

    def _factory(self) -> Callable[..., Any]:
        if self._agent_factory is not None: return self._agent_factory
        try:
            from openminion import Agent
        except ImportError as exc:
            raise RuntimeError(
                "OpenMinion is not installed. Install it with "
                "'python -m pip install -r requirements-openminion.txt'."
            ) from exc
        return Agent

    def generate(self, prompt: str) -> BrainResult:
        """Generate one response; no model-callable tool execution is enabled."""
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt must be a non-empty string")
        if len(prompt) > 50_000:
            raise ValueError("prompt exceeds the 50,000-character safety limit")
        with self._factory()(
            config_path=self.config_path, agent_id=self.agent_id,
            session_id=self.session_id, instructions=self.instructions, tools=[],
        ) as agent:
            result = agent.run(prompt, timeout_seconds=self.timeout_seconds)
        text = str(getattr(result, "text", "")).strip()
        if not text: raise RuntimeError("OpenMinion returned an empty response")
        return BrainResult(text, getattr(result, "session_id", None),
                           getattr(result, "run_id", None))
