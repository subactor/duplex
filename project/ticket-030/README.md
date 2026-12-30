# Ticket 030: Allow all workstreams to update MANIFEST.json integrity hashes

- **ID**: ticket-030
- **Owner**: gemini (agent:antigravity)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Add `MANIFEST.json` to `governancePaths` in `.governance/manifest.json`
(keeping `MANIFEST.json` listed in `governance.ownedPaths`, matching `TODO.md`
and `project/TICKETS.md`). Because `tools/verify011.py` requires `MANIFEST.json`
SHA-256 hashes to be updated in the same commit as any tracked file edit,
listing `MANIFEST.json` in `governancePaths` allows `application`
(`DUPLEX-010`, `DUPLEX-017`, `DUPLEX-030`, `DUPLEX-035`, `DUPLEX-036`),
`infrastructure` (`DUPLEX-006`, `DUPLEX-015`), and `integration` PRs to update
`MANIFEST.json` without triggering `GOV-WORKSTREAM-003`.

Bounded scope:
- `.governance/manifest.json`

## Acceptance criteria

- [ ] AC-01: `MANIFEST.json` is listed in `governancePaths` in `.governance/manifest.json` and retained in `governance.ownedPaths`.
- [ ] AC-02: `./project/governance-check.sh` reports `GOV-PASS` with 0 errors and 0 warnings.
- [ ] AC-03: `python3 -m tools.verify011`, `pytest`, and `wellman check` pass with 0 errors.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 48/100 |
| Complexity | M |
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
