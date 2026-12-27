# OpenMinion brain integration

## Architecture

Atlas can use OpenMinion as its language-model inference and session layer through the supported openminion.Agent Python API.

- OpenMinion: configured provider/model, inference, local session continuity, and runtime state.
- Atlas: metacognitive ledger, evidence provenance, structured reflection, and action screening.
- Human operator: provider credentials, source validation, persistence decisions, and consequential actions.

A generated response is not independent evidence. AtlasRuntime.ask() deliberately reflects the response with an empty supporting-evidence list and records that source verification has not been performed. The model output is not inserted into the evidence ledger.

## Install

OpenMinion is optional so the base Atlas environment stays lightweight. Python 3.11+ is required.

    python -m pip install -r requirements-openminion.txt

Configure OpenMinion through its own setup flow:

    openminion

Select the provider and model. Credentials belong in OpenMinion's local configuration/provider secret store; never commit them. A credential-free plumbing test can use:

    openminion config init --provider echo
    openminion run "hello"

Echo/demo mode tests local configuration and storage only; it does not demonstrate real model inference.

## Use from Python

    from atlas.metacognition import MetacognitiveLedger
    from atlas.openminion_brain import OpenMinionBrain
    from atlas.runtime import AtlasRuntime

    brain = OpenMinionBrain(
        config_path="~/.openminion/agents.json",
        agent_id="default",
        session_id="atlas-research-session",
        timeout_seconds=120,
    )
    atlas = AtlasRuntime(ledger=MetacognitiveLedger("Atlas"), brain=brain)
    report = atlas.ask("Summarize the question and identify what evidence is missing.")
    print(report.brain_response["text"])
    print(report.reflection["counterquestions"])

## Safety and boundaries

- The adapter uses the documented root Agent facade and explicitly passes tools=[]; no model-callable tools are exposed through this adapter.
- Provider/model configuration and local session storage remain owned by OpenMinion.
- Each turn has a bounded timeout and a 50,000-character prompt cap.
- Credentials are never embedded in source or adapter arguments.
- Atlas does not execute actions. An optional ActionProposal is only screened and remains unexecuted.
- A successful reflection is not fact-checking, proof, or a safety guarantee.
- Model output may be wrong, stale, biased, or fabricated. Independently verify claims before treating them as evidence.
- Do not send secrets, private personal information, or confidential case material to a hosted provider unless authorized and the provider's data terms have been reviewed.
- OpenMinion is an active alpha/public-preview project. This adapter depends on its documented root Agent API, not internal modules.

## Verification

    python -m unittest tests.test_openminion_brain -v
    python -m unittest discover -s tests -v

The integration tests inject a fake Agent factory and do not call a model, access credentials, or require network access. A real-provider test may incur provider charges and is intentionally not part of CI.
