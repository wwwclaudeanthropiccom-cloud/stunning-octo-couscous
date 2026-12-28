# xAI Cookbook integration

LLM LAB tracks the upstream xAI cookbook as an external source checkout. The upstream project contains runnable examples for xAI's Grok APIs; it is a reference and learning resource, not part of the Atlas runtime.

- Upstream: https://github.com/xai-org/xai-cookbook
- Reviewed upstream commit: `251399fe661f59231f5044794c3b6cc4ecaffd89`
- Upstream license: Beta Testing License (review `LICENSE` in the cloned source before redistribution or adaptation).
- Local checkout path: `integrations/xai-cookbook`

## Clone the source

From the LLM LAB repository root:

```bash
git clone https://github.com/xai-org/xai-cookbook.git integrations/xai-cookbook
git -C integrations/xai-cookbook checkout 251399fe661f59231f5044794c3b6cc4ecaffd89
```

Windows PowerShell users can run `scripts/clone-xai-cookbook.ps1`; macOS/Linux users can run `bash scripts/clone-xai-cookbook.sh`.

The cookbook is intentionally kept as a separate Git checkout rather than copied into Atlas. This preserves the upstream Git history and license and prevents third-party examples from silently becoming part of the production runtime. The clone is local and is not committed into LLM LAB.

## Useful upstream examples to evaluate

- `examples/prompt-injection-defenses`: defensive patterns for treating retrieved page content as untrusted.
- `examples/refund-agent-human-approval`: pause/resume and human approval before consequential actions.
- `examples/database-over-mcp`: constrained read-only database access through MCP.
- `examples/voice-agent-web` and `examples/live-interpreter`: realtime voice integration patterns.

These are candidate reference implementations only. Review each example's dependencies, permissions, data handling, and license before adapting it into Atlas or Wally. Do not execute cookbook examples with production credentials by default.

## Updating the checkout

Review upstream changes, then deliberately move to a reviewed commit:

```bash
git -C integrations/xai-cookbook fetch origin
git -C integrations/xai-cookbook checkout <reviewed-commit>
```

Keep the selected revision recorded in this document or in the relevant integration decision record so reviews remain reproducible.
