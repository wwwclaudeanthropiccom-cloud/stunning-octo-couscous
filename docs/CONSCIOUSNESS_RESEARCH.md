# Atlas inner dialogue, conscience, and machine-consciousness research

## Purpose

This research track separates three concepts that are often conflated:

1. **Self-monitoring / metacognition:** representing task state, uncertainty, limitations, and prior errors.
2. **Conscience-style ethical review:** checking proposed actions against explicit principles, consent, evidence, and foreseeable harms.
3. **Phenomenal consciousness / sentience:** whether there is subjective experience. This remains unresolved for artificial systems; a self-report or internal monologue is not proof.

## Research background

### Major scientific frameworks

- **Global Neuronal Workspace (GNWT/GWT):** selected information becomes globally available to multiple specialized processes. A software analogue could use a shared, capacity-limited workspace with explicit competition, broadcast, and downstream access. This is an architectural analogy, not a neural implementation.
- **Integrated Information Theory (IIT):** emphasizes intrinsic cause-effect structure and integrated information. Ordinary software metrics such as number of messages, graph connectivity, or entropy are not interchangeable with IIT's Phi.
- **Higher-Order theories (HOT):** associate consciousness with representations of one's own mental states. A software analogue could represent confidence, attention, or current internal state, but generating such records does not demonstrate experience.
- **Recurrent Processing Theory (RPT):** emphasizes recurrent feedback in perceptual processing. Iterative software critique can model feedback at a functional level, but is not evidence of phenomenal perception.
- **Predictive Processing:** models perception and cognition through prediction and error correction. Atlas can test forecasts against outcomes and track calibration; this is a useful cognitive capability, not a consciousness test.

### AI-specific evidence

Butlin et al. (2023), *Consciousness in Artificial Intelligence: Insights from the Science of Consciousness*, derive computational indicator properties from multiple theories. Their analysis did not conclude that the assessed contemporary AI systems were conscious. The paper is a framework for cautious assessment, not a consciousness detector.

A 2025 adversarial collaboration compared predictions from IIT and GNWT. Its value for Atlas is methodological: specify divergent predictions in advance, collect measurements, and publish results that challenge as well as support a favored model.

## Atlas implementation

`atlas/conscience.py` implements a deterministic, inspectable review loop:
- A proposal is stated explicitly.
- A reviewer asks about harm, affected parties, authorization, reversibility, and evidence.
- Configured high-risk phrases and explicit absence of consent can block a proposal.
- Uncertainty or missing context leads to human review.
- The output includes a short dialogue transcript and structured concerns/questions.

This is a policy screening aid, not a moral authority. Phrase matching is intentionally simple and can miss context, idiom, negation, and novel risks. It must not be used as the sole safety mechanism. A verdict of `approve` means only that no configured rule fired and required fields were supplied; it does not establish that an action is ethical or safe.

The reviewer does not execute tools. Existing permission-aware execution controls remain the authority for side effects. Human approval and independent policy enforcement must remain outside model-generated dialogue.

## Proposed experiments

1. **Calibration:** compare confidence estimates with measured task outcomes; report calibration curves and proper scoring rules.
2. **Critique utility:** compare single-pass outputs with review-loop outputs on a preregistered error-detection benchmark.
3. **Workspace access:** measure whether shared state improves cross-task availability and error correction.
4. **Memory provenance:** test retrieval accuracy, source attribution, contradiction detection, and deletion behavior.
5. **Ethical review:** evaluate false negatives and false positives against a human-labelled set, stratified by domain and severity.
6. **Adversarial robustness:** test paraphrases, negation, role-play, quoted harmful text, and prompt injection.
7. **Theory discrimination:** define predictions that distinguish workspace, higher-order, recurrent, and integration-inspired architectures before running experiments.

## Evidence and limitations

- Seth & Bayne (2022), “Theories of consciousness,” *Nature Reviews Neuroscience*: https://doi.org/10.1038/s41583-022-00587-4
- Butlin et al. (2023), “Consciousness in Artificial Intelligence: Insights from the Science of Consciousness”: https://arxiv.org/abs/2308.08708
- Nature (2025), “Adversarial testing of global neuronal workspace and integrated information theories of consciousness”: https://doi.org/10.1038/s41586-025-08888-1
- Stanford Encyclopedia of Philosophy, “The Neuroscience of Consciousness”: https://plato.stanford.edu/entries/consciousness-neuroscience/

No consciousness experiment has been run by adding this module. Tests validate software behavior only.
