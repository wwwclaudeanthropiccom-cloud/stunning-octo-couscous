# Atlas defensive security posture auditor

## Scope

The module atlas/security_audit.py provides low-impact checks for systems the operator owns or is explicitly authorized to assess. It performs one bounded HTTP GET to inspect selected response headers and cookie attributes, plus TCP connect-only checks over a capped port list. It does not authenticate, crawl, fuzz, exploit, brute-force, grab service banners, submit forms, use UDP, or modify target state.

An open port proves only that a TCP connection was accepted. A missing header is a configuration observation, not proof of exploitability. Severity labels are triage guidance, not CVSS scores.

## Run

From the repository root (Python 3.10+):

    python -m atlas.security_audit

The default target is loopback at http://127.0.0.1:8000. For a local service:

    python -m atlas.security_audit --url http://127.0.0.1:8000 --ports 8000,8443

A non-loopback target is blocked unless the operator acknowledges ownership or written permission:

    python -m atlas.security_audit --url https://staging.example.net --ports 443,8443 --acknowledge-authorization --authorization-note "Approved staging assessment SEC-123"

The acknowledgement is an operator assertion, not a verification of legal authority. Do not scan Targeted Justice, government, military, or any third-party infrastructure without specific authorization from the system owner.

## Safety controls

- Loopback is the only default permitted target; private LAN and public hosts are treated as remote.
- HTTP and TCP library functions both enforce the authorization gate.
- Redirects are limited to five and cross-origin redirects are blocked.
- TLS certificate validation remains enabled.
- HTTP uses one GET, requests a small byte range, and reads at most 8 KiB.
- TCP uses connect-only checks; no banner grabbing or protocol interaction.
- Port selection is capped at 128, concurrency at 16, and timeouts are bounded.
- Cookie values and arbitrary response headers are not written to reports. URL paths, queries, and fragments are omitted from report labels.
- No credentials, exploit payloads, or target-side files are collected.

## Output

Each run writes timestamped JSON and Markdown reports to --output-dir. Reports contain UTC timestamps, the authorization-scope label, selected HTTP metadata, open TCP ports, findings, and summary counts. Treat reports as operationally sensitive; review before sharing.

## Verification

    python -m unittest discover -s tests -v

The tests use a local HTTP server and loopback sockets only. They cover URL validation, port limits, authorization gates, header/cookie redaction, local TCP connect checks, report generation, and remote-target blocking.

## Limitations

- One URL does not represent every route, subdomain, user role, or application state.
- Header presence does not establish policy quality; CSP directives are not deeply parsed.
- Cookie parsing is intentionally minimal and does not determine whether a cookie is a session credential.
- DNS names may resolve to multiple addresses; the TCP scan pins to the first resolved address for that run.
- This is not a substitute for a scoped professional assessment, threat model, authenticated configuration review, or coordinated disclosure process.
