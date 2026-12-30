# Ticket 034: Align privacy, retention, and third-party consent disclosures with live server flow

- **ID**: ticket-034
- **Planfile ID**: DUPLEX-014
- **Owner**: gemini (agent:antigravity)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Remove hardcoded `127.0.0.1` / local-only privacy wording from `/studio/media`,
reflect the actual server host/protocol dynamically, publish a clear retention,
logging, and third-party recording consent notice at `/studio/privacy` and
`/studio/privacy.json`, and mark third-party consent legal sign-off explicitly
as `PENDING_OWNER_REVIEW`.

Bounded scope:
- `studio/ui/media.html`
- `studio/ui/media.js`
- `studio/ui/privacy.html`
- `studio/server.py`
- `tests/test_privacy014.py`
- `MANIFEST.json` (integrity hashes for modified/new files)

## Acceptance criteria

- [ ] AC-01: Panel copy accurately matches the real server data flow (loopback vs remote HTTPS/WSS host, zero hardcoded `127.0.0.1` claim).
- [ ] AC-02: Retention and logging behavior (`ram_only`, `access_log=False`, SQLite stores, `4096` live buffer, `DUPLEX_SESSION_MAX_SECONDS`) are documented in `/studio/privacy` and `/studio/privacy.json`.
- [ ] AC-03: Third-party recording consent notice is drafted and flagged `PENDING_OWNER_REVIEW` pending final human owner legal sign-off.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 56/100 |
| Complexity | M |
| Estimated effort | 60 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
