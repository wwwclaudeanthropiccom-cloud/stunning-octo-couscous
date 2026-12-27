# Security auditor change record

## 2026-12-27 — Add Atlas defensive posture auditor v2.0.0

- Before: the supplied prototype contained a tuple-indexing crash in port output, assumed its report directory existed, over-labelled missing headers as high severity, had no authorization gate, and lacked machine-readable reports and tests.
- Change: added atlas/security_audit.py, offline unit tests, operator documentation, and README navigation.
- Authorization: loopback is the default. Non-loopback inspection requires an explicit CLI acknowledgement and a non-empty authorization note. Python APIs also require an explicit grant. These controls do not verify legal authority.
- Safety: cross-origin redirects are blocked; TLS validation stays enabled; only selected security headers are retained; cookie values and URL query/path data are omitted from report labels; HTTP body samples are not persisted; TCP checks do not grab banners.
- Verification: py_compile passed and eight offline unit tests passed using loopback-only fixtures.
- Alternatives rejected: broad port ranges, banner grabbing, exploit execution, credential collection, and automatic CVSS scoring.
- Reversal condition: expand scope only with a documented authorized-assessment workflow, asset scope controls, and corresponding offline tests.
