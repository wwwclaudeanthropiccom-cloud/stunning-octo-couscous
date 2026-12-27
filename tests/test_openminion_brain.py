"""Tests for the OpenMinion brain adapter and Atlas integration."""
import json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from atlas.metacognition import MetacognitiveLedger
from atlas.openminion_brain import BrainResult, OpenMinionBrain
from atlas.reflection import JsonlJournal
from atlas.runtime import AtlasRuntime

class FakeAgent:
    def __init__(self, **kwargs): self.kwargs, self.prompts = kwargs, []
    def __enter__(self): return self
    def __exit__(self, *_args): return None
    def run(self, prompt, *, timeout_seconds):
        self.prompts.append((prompt, timeout_seconds))
        return SimpleNamespace(text="A cautious generated answer.", session_id="session-1", run_id="run-1")
class FakeBrain:
    def generate(self, prompt): return BrainResult("A cautious generated answer.", "session-1", "run-1")

class OpenMinionBrainTests(unittest.TestCase):
    def test_adapter_uses_supported_agent_facade_and_disables_tools(self):
        captured = {}
        def factory(**kwargs):
            captured.update(kwargs)
            return FakeAgent(**kwargs)
        result = OpenMinionBrain(agent_factory=factory, session_id="atlas-test").generate("Explain the evidence.")
        self.assertEqual(result.text, "A cautious generated answer.")
        self.assertEqual(result.session_id, "session-1")
        self.assertEqual(captured["tools"], [])
        self.assertEqual(captured["session_id"], "atlas-test")
        self.assertTrue(captured["instructions"])
    def test_prompt_validation(self):
        brain = OpenMinionBrain(agent_factory=lambda **kwargs: FakeAgent(**kwargs))
        for prompt in ("", "   ", "x" * 50001):
            with self.assertRaises(ValueError): brain.generate(prompt)
    def test_timeout_validation(self):
        with self.assertRaises(ValueError): OpenMinionBrain(timeout_seconds=0.1)
    def test_runtime_asks_brain_then_reflects_without_claiming_evidence(self):
        report = AtlasRuntime(MetacognitiveLedger("Atlas"), brain=FakeBrain()).ask("What does the record show?")
        self.assertEqual(report.brain_response["backend"], "openminion")
        self.assertEqual(report.brain_response["run_id"], "run-1")
        self.assertFalse(report.execution_performed)
        self.assertFalse(report.consciousness_established)
        self.assertEqual(report.reflection["supporting_evidence"], ())
        self.assertTrue(any("no cited supporting evidence" in q.lower()
                            for q in report.reflection["counterquestions"]))
    def test_ask_requires_configured_brain(self):
        with self.assertRaises(ValueError): AtlasRuntime(MetacognitiveLedger("Atlas")).ask("Hello")
    def test_custom_brain_result_is_supported(self):
        class CustomBrain:
            def generate(self, prompt): return SimpleNamespace(text="Custom answer", session_id="s", run_id="r")
        report = AtlasRuntime(MetacognitiveLedger("Atlas"), brain=CustomBrain()).ask("Hello")
        self.assertEqual(report.brain_response["backend"], "custom")
        self.assertEqual(report.brain_response["text"], "Custom answer")
    def test_persisted_brain_report_contains_model_output_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            journal = JsonlJournal(Path(temp) / "brain.jsonl")
            report = AtlasRuntime(MetacognitiveLedger("Atlas"), journal=journal,
                                  brain=FakeBrain()).ask("Explain.", persist=True)
            rows = journal.read_all()
            self.assertEqual(len(rows), 2)
            saved = json.loads(rows[1]["note"])
            self.assertEqual(saved["brain_response"]["run_id"], "run-1")
            self.assertEqual(report.brain_response["session_id"], "session-1")
    def test_persist_requires_journal_before_calling_provider(self):
        class MustNotRun:
            def generate(self, prompt): raise AssertionError("provider must not be called")
        runtime = AtlasRuntime(MetacognitiveLedger("Atlas"), brain=MustNotRun())
        with self.assertRaises(ValueError): runtime.ask("Hello", persist=True)

if __name__ == "__main__": unittest.main()
