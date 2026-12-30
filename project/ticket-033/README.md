# Ticket 033: Handle network drops, tab sleep, and session resume with speech gap marker

- **ID**: ticket-033
- **Planfile ID**: DUPLEX-013
- **Owner**: gemini (agent:antigravity)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Make live sessions resilient to network loss, mobile tab sleep (`visibilitychange` /
`freeze`), and the server speech session time limit: cleanly release camera and
microphone on suspend, clearly mark any potential lost speech segment, allow
resuming without reloading the page, and make `DUPLEX_SESSION_MAX_SECONDS`
configurable (`30..3600`, default `300`).

Bounded scope:
- `studio/speech.py`
- `studio/media.py`
- `studio/ui/media.html`
- `studio/ui/media.css`
- `studio/ui/media.js`
- `tests/test_resilience013.py`
- `MANIFEST.json` (integrity hashes for modified/new files)

## Acceptance criteria

- [ ] AC-01: After network recovery (`offline` -> `online`) or session limit timeout, the user can resume the session via `#resume` without reloading the page.
- [ ] AC-02: Lost/interrupted speech segments are explicitly marked (`[przerwa — możliwa utrata fragmentu mowy]` and `data-gap="1"`).
- [ ] AC-03: Tab sleep (`visibilitychange` with `document.hidden`, `freeze`) immediately releases camera and microphone tracks and closes active sockets.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 60/100 |
| Complexity | L |
| Estimated effort | 63 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
