# Ticket 035: Add governed goal.yaml for release and Python publishing policy

- **ID**: ticket-035
- **Planfile ID**: DUPLEX-037
- **Owner**: gemini (agent:antigravity)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Add minimal `goal.yaml` declaring governed version files (`VERSION`,
`pyproject.toml:version`), pull-request delivery policy, and safe default
`publish_enabled: false` until release/licensing gates (`DUPLEX-004`,
`DUPLEX-045`) are approved.

Bounded scope:
- `goal.yaml`

## Acceptance criteria

- [ ] AC-01: `goal.yaml` exists declaring version files and Python publishing policy.
- [ ] AC-02: `wellman check` no longer reports `PYTHON-GOAL-001`.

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
| Estimated effort | 48 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
