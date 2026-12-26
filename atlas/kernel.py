"""A small, permission-aware execution kernel for Atlas.

This module does not call an LLM or execute arbitrary code. Higher-level
reasoning systems may propose plans, but only explicitly registered tools
can run, and side-effecting tools require an explicit approval grant.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping


class ToolNotFoundError(LookupError):
    """Raised when a plan references an unregistered tool."""


class ApprovalRequiredError(PermissionError):
    """Raised when a side-effecting tool lacks an approval grant."""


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
    """Explicit allowlist of callable tools; no dynamic imports or eval."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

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
        approved_tools: frozenset[str] = frozenset(),
    ) -> ExecutionResult:
        spec = self._tools.get(step.tool)
        if spec is None:
            raise ToolNotFoundError(f"Tool is not registered: {step.tool}")
        if spec.side_effecting and spec.name not in approved_tools:
            raise ApprovalRequiredError(
                f"Explicit approval is required before running: {spec.name}"
            )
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
    approved_tools: frozenset[str] = frozenset(),
) -> list[ExecutionResult]:
    """Execute a plan in order, stopping on policy errors or tool failures."""
    results: list[ExecutionResult] = []
    for step in steps:
        result = registry.execute(step, approved_tools=approved_tools)
        results.append(result)
        if result.status != "success":
            break
    return results
