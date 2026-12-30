# Ticket 029: Adopt new-project governance and docs pin

- **ID**: ticket-029
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Planfile: `DUPLEX-003`, `DUPLEX-038`.

Install the published `wellmanifest/new-project` `0.20.189` (`7538c11771d58356fddf5bcf8d4d2dfa829d3872`) governance, pin `wellmanifest/docs` `0.7.0` (`3c44d73f5c8c80d4db7c46777b9fc82439343d3f`) in `.governance/docs.json`, bind Planfile GitHub sync (`DUPLEX-038`) in `.planfile/duplex.planfile.yaml`, map `subactor/duplex` directories to workstreams in `.governance/manifest.json`, add `[tool.wellmanifest]` and pytest gate hook in `pyproject.toml`, and pin container base images (`Dockerfile`, `Dockerfile.tests`, `compose.yaml`).

No Duplex media, STT, OCR, or Studio runtime behavior changes.

## Acceptance criteria

- [ ] AC-01: `./project/governance-check.sh`, `python3 -m tools.verify011`, and `docker compose -f compose.tests.yaml run --rm --build tests` pass.
