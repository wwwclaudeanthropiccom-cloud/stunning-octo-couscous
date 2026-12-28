"""Permission-aware execution kernel with exact-action human approvals."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

from atlas.agent_safety import ApprovalStore, canonical_json


class ToolNotFoundError(LookupError):
    """Raised when a plan references an unregistered tool."""


class ApprovalRequiredError(PermissionError):
    """Raised when an exact, current, single-use approval is missing."""


class ToolPolicyError(PermissionError):
    """Raised when a tool is not permitted in the current task phase."""


@dataclass(frozen=True)
class ToolSpec:
    name: str
    function: Callable[[Mapping[str, Any]], Any]
    side_effecting: bool = False
    description: str = ""


@dataclass(frozen=True)
class PlanStep:
    tool: str
    arguments: Mapping[str, Any]


@dataclass(frozen=True)
class ExecutionResult:
    tool: str
    status: str
    output: Any = None
    error: str | None = None


class ToolRegistry:
    """Explicit tool allowlist. Authorization is enforced outside the model."""

    def __init__(self, approval_store: ApprovalStore | None = None) -> None:
        self._tools: dict[str, ToolSpec] = {}
        self.approval_store = approval_store

    def register(self, spec: ToolSpec) -> None:
        if not spec.name or spec.name in self._tools:
            raise ValueError("Tool names must be non-empty and unique")
        self._tools[spec.name] = spec

    def describe(self) -> list[dict[str, Any]]:
        return [
            {"name": tool.name, "side_effecting": tool.side_effecting,
             "description": tool.description}
            for tool in sorted(self._tools.values(), key=lambda item: item.name)
        ]

    def execute(
        self,
        step: PlanStep,
        *,
        allowed_tools: frozenset[str] | None = None,
        approval_id: str | None = None,
        destination: str = "",
    ) -> ExecutionResult:
        spec = self._tools.get(step.tool)
        if spec is None:
            raise ToolNotFoundError(f"Tool is not registered: {step.tool}")
        if allowed_tools is not None and spec.name not in allowed_tools:
            raise ToolPolicyError(f"Tool is not allowed in this task phase: {spec.name}")
        if not isinstance(step.arguments, Mapping):
            raise ValueError("Tool arguments must be a JSON object")
        # Reject unserializable values and NaN/Infinity before any tool sees them.
        canonical_json(dict(step.arguments))
        if spec.side_effecting:
            if self.approval_store is None or not approval_id:
                raise ApprovalRequiredError("An exact-action human approval is required")
            try:
                self.approval_store.consume(
                    approval_id, tool=spec.name, arguments=dict(step.arguments),
                    destination=destination,
                )
            except (KeyError, PermissionError, ValueError) as exc:
                raise ApprovalRequiredError(str(exc)) from exc
        try:
            output = spec.function(dict(step.arguments))
        except Exception as exc:
            return ExecutionResult(
                tool=spec.name, status="error",
                error=f"{type(exc).__name__}: {exc}",
            )
        return ExecutionResult(tool=spec.name, status="success", output=output)


def execute_plan(
    steps: list[PlanStep],
    registry: ToolRegistry,
    *,
    allowed_tools_by_step: Sequence[frozenset[str]] | None = None,
) -> list[ExecutionResult]:
    """Execute in order, stopping on policy errors or tool failures.

    Side-effecting steps are intentionally not auto-approved by this helper.
    A caller must obtain a separately recorded approval and execute that step
    with its approval ID.
    """
    if allowed_tools_by_step is not None and len(allowed_tools_by_step) != len(steps):
        raise ValueError("allowed_tools_by_step must match the number of steps")
    results: list[ExecutionResult] = []
    for index, step in enumerate(steps):
        allowed = allowed_tools_by_step[index] if allowed_tools_by_step is not None else None
        result = registry.execute(step, allowed_tools=allowed)
        results.append(result)
        if result.status != "success":
            break
    return results
