"""Tests for Atlas's permission-aware tool execution kernel."""
import unittest

from atlas.kernel import (
    ApprovalRequiredError, PlanStep, ToolNotFoundError, ToolRegistry,
    ToolSpec, execute_plan,
)


class KernelTests(unittest.TestCase):
    def setUp(self):
        self.registry = ToolRegistry()
        self.registry.register(ToolSpec(
            name="sum", function=lambda args: args["a"] + args["b"],
            description="Add two numbers.",
        ))
        self.registry.register(ToolSpec(
            name="publish", function=lambda args: {"published": args["item"]},
            side_effecting=True, description="Publish an item externally.",
        ))

    def test_read_only_tool_runs_without_approval(self):
        result = self.registry.execute(PlanStep("sum", {"a": 2, "b": 3}))
        self.assertEqual(result.status, "success")
        self.assertEqual(result.output, 5)

    def test_side_effect_requires_explicit_approval(self):
        with self.assertRaises(ApprovalRequiredError):
            self.registry.execute(PlanStep("publish", {"item": "draft"}))

    def test_approved_side_effect_runs(self):
        result = self.registry.execute(
            PlanStep("publish", {"item": "draft"}),
            approved_tools=frozenset({"publish"}),
        )
        self.assertEqual(result.output, {"published": "draft"})

    def test_unknown_tool_is_rejected(self):
        with self.assertRaises(ToolNotFoundError):
            self.registry.execute(PlanStep("shell", {"command": "anything"}))

    def test_plan_stops_after_tool_error(self):
        self.registry.register(ToolSpec(
            name="fail", function=lambda args: 1 / 0,
        ))
        results = execute_plan([
            PlanStep("fail", {}),
            PlanStep("sum", {"a": 1, "b": 1}),
        ], self.registry)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].status, "error")


if __name__ == "__main__":
    unittest.main()
