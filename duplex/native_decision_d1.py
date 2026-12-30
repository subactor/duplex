"""Offline subset of process-envelope.zip / src/process_envelope/decision_d1.py. No actions or network."""

from __future__ import annotations

import math
from types import SimpleNamespace as TicketDiagnosis
from typing import Any, Mapping, Sequence

ABSTENTION_OPTIONS = {
    "NO_MATCH": "None of the listed remediation options apply to this ticket.",
    "CLARIFY": "Required ticket or repository facts are missing.",
    "DEFER_TO_OWNER": "Defer to repository owner without selecting an option.",
}
_SIGNAL_PHRASES = {
    "reg_sec_secret_literal": "REG-SEC-001 secret literal detected",
    "external_credential_error": "external credential or permission failure",
    "retry_exhausted": "execution retries exhausted (attempt >= max_attempts)",
    "lease_expired": "running execution lease expired",
    "gov_work_start_conflict": "GOV-WORK-START-001 foreign active worktree scope reservation",
    "dirty_primary_checkout": "dirty primary checkout with uncommitted changes",
    "gov_sync_repo_mismatch": "GOV-SYNC-001 required-checks.json repository mismatch",
    "missing_new_ticket_allocator": "pre-commit requires ticket branch without project/new-ticket.sh",
    "broken_tickets_index": "broken or dirty project/TICKETS.md governance index",
    "code_monolith_limit": "module exceeds 500 lines or fails AST validation",
    "shell_or_test_failure": "shell command or pytest verification failed",
    "missing_process_envelope_v2": "missing process-envelope:v2 contract",
    "not_in_managed_catalog": "repository not yet in managed catalog or fleet admission",
    "untracked_source_catalog": "untracked catalog missing from origin/main",
}


def _short_option_key(rule_id: str) -> str:
    return rule_id.split(":", 1)[-1].replace("-", "_")


def _format_incident_sentence(diagnosis: TicketDiagnosis) -> str:
    readable = [_SIGNAL_PHRASES.get(sig, sig.replace("_", " ")) for sig in diagnosis.signals]
    detail = diagnosis.blocker_detail.strip()
    repo = diagnosis.repository or "unknown repository"
    admitted = "admitted" if diagnosis.admitted else "not yet in fleet catalog"
    signals_txt = "; ".join(readable) if readable else "missing process-envelope:v2"
    if detail:
        return f"Ticket {diagnosis.ticket_id} in {repo} ({admitted}): {detail}. Observed issues: {signals_txt}."
    return f"Ticket {diagnosis.ticket_id} in {repo} ({admitted}). Observed issues: {signals_txt}."


def _validate_probabilities(dist: Any, expected_keys: set[str]) -> dict[str, float]:
    if not isinstance(dist, Mapping) or set(dist.keys()) != expected_keys:
        raise ValueError("Probability keys mismatch")
    out: dict[str, float] = {}
    for k, v in dist.items():
        if type(v) not in (int, float) or not math.isfinite(float(v)) or not 0.0 <= float(v) <= 1.0:
            raise ValueError(f"Invalid probability for {k}: {v!r}")
        out[str(k)] = float(v)
    if abs(sum(out.values()) - 1.0) > 0.01:
        raise ValueError(f"Probabilities must sum to 1.0, got {sum(out.values()):.4f}")
    return out


class D1DecisionClient:
    model = "d1:2b"
    timeout_seconds = 12.0

    def build_decide_packet(
        self,
        diagnosis: TicketDiagnosis,
        candidate_rules: Sequence[Mapping[str, Any]],
    ) -> tuple[dict[str, Any], dict[str, str]]:
        """Build calibrated `/v1/decide` payload + short-key -> canonical rule_id mapping."""
        options: dict[str, str] = {}
        key_to_rule: dict[str, str] = {}
        for entry in candidate_rules:
            rid = str(entry.get("id") or "").strip()
            if not rid:
                continue
            short_key = _short_option_key(rid)
            key_to_rule[short_key] = rid
            key_to_rule[rid] = rid
            options[short_key] = str(entry.get("desc") or entry.get("uri") or rid)[:240]
        options.update(ABSTENTION_OPTIONS)
        payload = {
            "model": self.model,
            "offline": True,
            "state": {"incident": _format_incident_sentence(diagnosis)},
            "questions": [
                {
                    "id": "rule",
                    "type": "choice",
                    "question": "Which remediation action should be selected for this incident?",
                    "options": options,
                }
            ],
            "timeout": round(self.timeout_seconds, 2),
        }
        return payload, key_to_rule

    def build_decide_payload(
        self, diagnosis: TicketDiagnosis, candidate_rules: Sequence[Mapping[str, Any]]
    ) -> dict[str, Any]:
        payload, _ = self.build_decide_packet(diagnosis, candidate_rules)
        return payload
