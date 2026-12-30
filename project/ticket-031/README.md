# Ticket 031: Support configured HTTPS and WSS origins with trusted proxy validation

- **ID**: ticket-031
- **Planfile ID**: DUPLEX-010
- **Owner**: gemini (agent:antigravity)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Replace hardcoded `localhost`/`127.0.0.1` + `http://` + `ws://` checks with a
validated `OriginPolicy` loaded from environment (`DUPLEX_ALLOWED_ORIGINS`,
`DUPLEX_TRUSTED_PROXIES`, `DUPLEX_ALLOW_LOCALHOST`), defaulting strictly to
loopback HTTP when unconfigured.

Bounded scope:
- `duplex/origin.py`
- `duplex/api.py`
- `studio/media.py`
- `studio/server.py`
- `studio/__main__.py`
- `studio/ui/media.js`
- `tests/test_origin010.py`
- `MANIFEST.json` (integrity hashes for modified/new files)

## Acceptance criteria

- [ ] AC-01: Allowed origins and trusted proxies come from configuration, defaulting to localhost-only HTTP with proxy headers disabled.
- [ ] AC-02: `https` and `wss` work (including dynamic CSP `connect-src 'self' wss://...` and `media.js` protocol selection), while foreign `Host` and `Origin` (and plaintext non-loopback `http://`) are rejected in tests.
- [ ] AC-03: `X-Forwarded-Proto` and `X-Forwarded-Host` are honored only from configured trusted proxy IPs/CIDRs and ignored from untrusted clients.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 68/100 |
| Complexity | L |
| Estimated effort | 70 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
