"""Tests for Atlas's permission-aware tool execution kernel."""
import tempfile
import unittest
from pathlib import Path

from atlas.agent_safety import ApprovalStore
from atlas.kernel import (
    ApprovalRequiredError, PlanStep, ToolNotFoundError, ToolPolicyError,
    ToolRegistry, ToolSpec, execute_plan,
)


class KernelTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.approvals = ApprovalStore(Path(self.temp.name) / "approvals.sqlite3")
        self.registry = ToolRegistry(self.approvals)
        self.registry.register(ToolSpec(
            name="sum", function=lambda args: args["a"] + args["b"],
            description="Add two numbers.",
        ))
        self.registry.register(ToolSpec(
            name="publish", function=lambda args: {"published": args["item"]},
            side_effecting=True, description="Publish an item externally.",
        ))

    def tearDown(self):
        self.temp.cleanup()

    def test_read_only_tool_runs_without_approval(self):
        result = self.registry.execute(PlanStep("sum", {"a": 2, "b": 3}))
        self.assertEqual(result.status, "success")
        self.assertEqual(result.output, 5)

    def test_side_effect_requires_exact_approval(self):
        with self.assertRaises(ApprovalRequiredError):
            self.registry.execute(PlanStep("publish", {"item": "draft"}))

    def test_exactly_approved_side_effect_runs_once(self):
        args = {"item": "draft"}
        approval = self.approvals.request(tool="publish", arguments=args, destination="feed")
        self.approvals.decide(approval, approved=True, decided_by="human")
        result = self.registry.execute(
            PlanStep("publish", args), approval_id=approval, destination="feed"
        )
        self.assertEqual(result.output, {"published": "draft"})
        with self.assertRaises(ApprovalRequiredError):
            self.registry.execute(
                PlanStep("publish", args), approval_id=approval, destination="feed"
            )

    def test_changed_arguments_and_destination_are_rejected(self):
        approval = self.approvals.request(
            tool="publish", arguments={"item": "draft"}, destination="feed"
        )
        self.approvals.decide(approval, approved=True, decided_by="human")
        with self.assertRaises(ApprovalRequiredError):
            self.registry.execute(
                PlanStep("publish", {"item": "altered"}),
                approval_id=approval, destination="other-feed",
            )

    def test_unknown_tool_is_rejected(self):
        with self.assertRaises(ToolNotFoundError):
            self.registry.execute(PlanStep("shell", {"command": "anything"}))

    def test_task_phase_allowlist_is_enforced(self):
        with self.assertRaises(ToolPolicyError):
            self.registry.execute(
                PlanStep("publish", {"item": "draft"}),
                allowed_tools=frozenset({"sum"}),
            )

    def test_plan_stops_after_tool_error(self):
        self.registry.register(ToolSpec(name="fail", function=lambda args: 1 / 0))
        results = execute_plan([
            PlanStep("fail", {}),
            PlanStep("sum", {"a": 1, "b": 1}),
        ], self.registry)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].status, "error")


if __name__ == "__main__":
    unittest.main()
