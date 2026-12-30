# Ticket 036: Add --version introspection to Duplex and Studio CLI entry points

- **ID**: ticket-036
- **Planfile ID**: DUPLEX-036
- **Owner**: gemini (agent:antigravity)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Add `-V` / `--version` introspection reporting source version and installed
distribution metadata (`subactor-duplex`) to `duplex.__main__`
(`registry-duplex`) and `studio.__main__` (`registry-studio`,
`subactor-duplex`), clearing all three `PYTHON-DIST-002` warnings.

Bounded scope:
- `duplex/__init__.py`
- `duplex/__main__.py`
- `studio/__main__.py`
- `tests/test_cli_version.py`
- `MANIFEST.json` (integrity hashes for modified/new files)

## Acceptance criteria

- [ ] AC-01: `registry-duplex --version`, `registry-studio --version`, and `subactor-duplex --version` return consistent source version and package metadata.
- [ ] AC-02: `wellman check` reports zero `PYTHON-DIST-002` warnings.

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
| Estimated effort | 61 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
