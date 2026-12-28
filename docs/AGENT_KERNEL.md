# Atlas agent safety integration

This implementation adapts selected defensive patterns from xAI's cookbook into Atlas-native Python modules. It does not copy the upstream TypeScript applications.

## Integrated controls

### 1. Treat retrieved content as untrusted data

Use `UntrustedContent.wrap(source, content)` for webpage, email, document, MCP, and tool-result content before adding it to a model context. Its payload labels the trust level, preserves source provenance, and includes a SHA-256 content fingerprint. The label is context for the planner, not a security boundary: the host must still enforce tool permissions and approvals.

### 2. Least-privilege tool access

Pass an `allowed_tools` set for each task phase to `ToolRegistry.execute`. Research phases should receive read-only tools; delivery phases should receive only the narrowly required delivery tool. Unknown tools and tools outside the phase allowlist are rejected before execution.

### 3. Exact-action human approval

Side-effecting `ToolSpec` entries require an `ApprovalStore` approval. The approval binds the exact tool name, complete canonical JSON arguments, and destination. Any change invalidates the approval. Approvals expire, require a named human decision-maker, and can be consumed exactly once. A tool-name-only grant is no longer supported.

### 4. Durable decisions and audit trail

`ApprovalStore` persists pending approvals and decisions in SQLite. It records request, approval/rejection, expiry, and consumption events in a hash-chained audit table. This detects accidental or partial edits to the chain; it is not immutable against a local administrator who can rewrite the database. Back up and protect the database file with the host application's OS-level controls.

### 5. Read-only MCP/database boundary

`query_read_only` opens SQLite in read-only mode and installs a SQLite authorizer that permits only SELECT/read/function/recursive operations. It blocks writes, schema changes, ATTACH/DETACH, PRAGMA, and transactions. It accepts one statement through sqlite3.execute, caps rows and result size, and does not rely on a prompt or a regex as its security boundary.

## Example: approved side effect

```python
from atlas.agent_safety import ApprovalStore
from atlas.kernel import PlanStep, ToolRegistry, ToolSpec

approvals = ApprovalStore("private/approvals.sqlite3")
tools = ToolRegistry(approvals)
tools.register(ToolSpec("publish", publish_item, side_effecting=True))

args = {"item_id": "draft-42", "visibility": "private"}
approval_id = approvals.request(
    tool="publish", arguments=args, destination="workspace:team-alpha"
)
# A trusted UI or operator must review the exact action and call decide().
approvals.decide(approval_id, approved=True, decided_by="reviewer@example.test")

result = tools.execute(
    PlanStep("publish", args), approval_id=approval_id,
    destination="workspace:team-alpha",
)
```

## Operational and migration notes

- Existing callers that used `approved_tools={"tool_name"}` must migrate to the approval workflow. This is an intentional security-breaking change: a broad grant is not equivalent to consent for a particular action.
- The approval database is local application state. Do not commit live approval databases, tokens, credentials, or raw model conversations.
- Approval consumption is atomic and single-use. For external systems, also pass a stable idempotency key to the external API; a local approval ledger alone cannot guarantee exactly-once behavior if a process crashes after the remote side effect but before recording its result.
- The hash chain is tamper-evident, not tamper-proof. For stronger evidence, periodically export signed checkpoints to an independently controlled location.
- Prompt-injection defenses are layered. Delimiting or labelling untrusted content is never sufficient by itself; enforce allowlists, schema validation, destination restrictions, and approvals in host code.
- This work adds no model API dependency and does not execute cookbook sample apps.
