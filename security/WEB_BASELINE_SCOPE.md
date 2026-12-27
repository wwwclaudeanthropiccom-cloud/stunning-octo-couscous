# Authorized web baseline checker

The companion local utility is intentionally limited to HTTP GET requests, an exact hostname allowlist, a small redirect budget, and response-header/cookie-attribute checks. It does not brute-force, fuzz, enumerate hidden paths, exploit vulnerabilities, or send state-changing requests. Use only on systems you own or have written permission to assess. Findings are leads, not a penetration-test certification.

Example scope declaration:

```text
Target: https://staging.example.org
Authorized hostname: staging.example.org
Allowed method: GET only
Maximum redirects: 3, same allowlisted hostname
Window / owner / emergency contact: document before testing
```
