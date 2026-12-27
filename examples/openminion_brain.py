"""Run an Atlas turn through the configured OpenMinion brain."""
from __future__ import annotations
import argparse
from atlas.metacognition import MetacognitiveLedger
from atlas.openminion_brain import OpenMinionBrain
from atlas.runtime import AtlasRuntime

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", nargs="?", default="Explain the difference between evidence and allegation.")
    parser.add_argument("--config", default=None, help="OpenMinion agents.json path")
    parser.add_argument("--agent", default=None, help="Configured OpenMinion agent id")
    parser.add_argument("--session", default="atlas-openminion-example")
    parser.add_argument("--timeout", type=float, default=120.0)
    args = parser.parse_args()
    brain = OpenMinionBrain(config_path=args.config, agent_id=args.agent,
                            session_id=args.session, timeout_seconds=args.timeout)
    atlas = AtlasRuntime(ledger=MetacognitiveLedger("Atlas"), brain=brain)
    report = atlas.ask(args.prompt)
    print(report.brain_response["text"])
    print("\nAtlas counterquestions:")
    for question in report.reflection["counterquestions"]: print(f"- {question}")
    print(f"\nSession: {report.brain_response['session_id']}")
    print(f"Disposition: {report.disposition} (no action executed)")
    return 0

if __name__ == "__main__": raise SystemExit(main())
