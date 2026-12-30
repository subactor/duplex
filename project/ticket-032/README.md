# Ticket 032: Make media panel mobile-friendly with camera and microphone selection

- **ID**: ticket-032
- **Planfile ID**: DUPLEX-017
- **Owner**: gemini (agent:antigravity)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Add front/rear camera (`facingMode`) and specific camera/microphone device
selectors to `/studio/media`, and harden responsive CSS/touch targets for
360 px viewports so the `subactor/mobile` 4-viewport audit passes cleanly.

Bounded scope:
- `studio/ui/media.html`
- `studio/ui/media.css`
- `studio/ui/media.js`
- `tests/media010.cjs`
- `tests/test_mobile017.py`
- `MANIFEST.json` (integrity hashes for modified/new files)

## Acceptance criteria

- [ ] AC-01: Front/rear camera (`environment`/`user`) and specific camera/microphone device selectors are present and reflected in `getUserMedia` constraints.
- [ ] AC-02: Touch targets (>=44 px) and layout readability work cleanly from 360 px width with zero horizontal overflow or clipping.
- [ ] AC-03: `subactor/mobile` responsive evaluation returns `PASS` across all 4 default viewports (`360x800`, `390x844`, `768x1024`, `1440x900`).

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
