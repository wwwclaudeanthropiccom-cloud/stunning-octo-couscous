# Atlas agent-kernel design

## Purpose

The first agent foundation is a permission-aware tool execution kernel. It is
deliberately not presented as a general intelligence system: it does not
generate plans with an LLM, browse, run shell commands, or execute arbitrary
code. It provides a small, testable boundary for future reasoning components.

## Current contract

- Tools must be explicitly registered in a `ToolRegistry`.
- A plan can invoke only registered tool names.
- Tools are read-only by default.
- A tool marked `side_effecting=True` cannot run unless its name is included
  in an explicit approval grant for that execution.
- Tool exceptions become structured error results, and a plan stops after a
  tool error.
- No dynamic imports, `eval`, shell execution, or implicit network access are
  provided by the kernel.

## Example

```python
from atlas.kernel import PlanStep, ToolRegistry, ToolSpec, execute_plan

tools = ToolRegistry()
tools.register(ToolSpec("add", lambda args: args["a"] + args["b"]))
results = execute_plan([PlanStep("add", {"a": 2, "b": 3})], tools)
print(results[0].output)  # 5
```

## Next stages

1. Add structured task and plan schemas with validation.
2. Add a persistent, privacy-conscious audit trail (store hashes and metadata
   by default, not raw prompts or secrets).
3. Add retrieval memory with provenance and user-controlled retention.
4. Connect a model planner behind an interface, with tool outputs treated as
   untrusted input.
5. Add task-level evaluations, adversarial tests, and human review for
   high-impact actions.

## Design rule

Model-generated text is a proposal, not authority. Authorization is enforced
outside the model by the execution kernel and the host application.
