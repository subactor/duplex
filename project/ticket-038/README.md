# Ticket 038: FBB-03 Consent-bound Booking Bridge SIP audio adapter

- **ID**: ticket-038
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-31

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION from the owner on 2026-12-31 for the Atlas
r6.85 proposals. FBB-03, PLF-44416, subactor/duplex#54. Handle trusted PBX
events and synthetic PCM locally. No outbound traffic or live call is authorized.
A trusted switch retains responsibility for validating signaling and caller identity.

## Acceptance criteria

- [x] AC-01: Simulate both directions with two synthetic SIP endpoints and prevent identity substitution.
- [x] AC-02: Enforce callback consent, interruption, expiry, handoff and bounded clarification.
- [x] AC-03: Exercise the existing offline Polish recognizer on synthetic audio and preserve uncertainty.

Offline verification passed on two synthetic PBX extensions. All nine voice tests
passed in the isolated media container including Polish Vosk. No telephone
service was contacted. The full local suite passed with three skips.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 51 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
