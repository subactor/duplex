# Ticket 037: Add scheduled and on-demand compose011 browser E2E workflow

- **ID**: ticket-037
- **Planfile ID**: DUPLEX-031
- **Owner**: gemini (agent:antigravity)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Add a scheduled (nightly) and on-demand (`workflow_dispatch`) GitHub Actions
workflow `.github/workflows/e2e-compose011.yml` that runs the full
`tools.compose011` browser/noVNC/WebRTC/Vosk/OCR qualification suite off the
developer machine, uploads the JSON report artifact, and opens/comments on an
alert issue upon failure. All actions are SHA-pinned and inputs are passed via
`env:` with numeric port validation.

Bounded scope:
- `.github/workflows/e2e-compose011.yml`

## Acceptance criteria

- [ ] AC-01: `compose011` runs nightly (`schedule`) and on demand (`workflow_dispatch`) on GitHub runner or configured `DUPLEX_E2E_RUNNER`.
- [ ] AC-02: JSON report (`artifacts/compose011-report.json`) is uploaded as a workflow artifact and summarized in `$GITHUB_STEP_SUMMARY`.
- [ ] AC-03: Failure triggers a GitHub alert issue comment/creation with run URL and bounded report excerpt.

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
