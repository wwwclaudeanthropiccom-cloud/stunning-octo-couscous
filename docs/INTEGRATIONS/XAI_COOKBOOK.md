# xAI Cookbook integration

The upstream cookbook remains a separately licensed reference checkout. The selected defensive patterns have been implemented natively in Atlas; see [Atlas agent safety integration](../AGENT_KERNEL.md) for the concrete modules, tests, and migration notes.

Upstream: https://github.com/xai-org/xai-cookbook
Reviewed source revision: `251399fe661f59231f5044794c3b6cc4ecaffd89`
License: Beta Testing License in the upstream repository. Review that license before copying or redistributing upstream files.

Useful upstream references:
- `examples/prompt-injection-defenses`: untrusted content, per-step tool allowlists, argument checks, human confirmation.
- `examples/refund-agent-human-approval`: durable approval state, stop/resume, audit trail, idempotency.
- `examples/database-over-mcp`: server-enforced read-only SQL, row/time limits, narrow MCP tool surface.

Atlas implementation is Python-native and intentionally does not copy the TypeScript sample applications or require the Grok SDK.