"""Offline data functions from doctor-agent.zip (src/ifuri_doctor/d1_advisor.py). No network or execution code."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any


class UriBusD1Error(ValueError):
    pass


DEFAULT_MODEL = "d1:2b"
DEFAULT_TIMEOUT_SECONDS = 12.0
_QUESTION_ID = "doctor_next_action"
DOCTOR_NEXT_ACTIONS = {
    "proc://subactor/validator-agent/reconcile/v1": {
        "action_class": "A",
        "target_agent": "validator-agent",
        "description": "Pull request is READY_TO_MERGE for independent Validator review and merge.",
    },
    "proc://subactor/resolve-agent/repair-pr/v1": {
        "action_class": "B",
        "target_agent": "resolve-agent",
        "description": "Pull request has merge conflicts or failing/pending checks requiring PR resolution.",
    },
    "proc://subactor/repair-agent/queue/v1": {
        "action_class": "B",
        "target_agent": "repair-agent",
        "description": "Environment or diagnostic scan reports failed, blocked, degraded, or critical/high findings.",
    },
    "proc://heyasa/ticket/escalate-owner/v1": {
        "action_class": "C",
        "target_agent": "owner",
        "description": "Pull request is BLOCKED_BY_REVIEW, DRAFT, or requires explicit human owner decision.",
    },
    "proc://subactor/doctor-agent/idle/v1": {
        "action_class": "A",
        "target_agent": "doctor-agent",
        "description": "Environment is healthy and no actionable findings or PR blockers exist.",
    },
}


def _extract_choice(raw_answer: Any) -> str:
    if isinstance(raw_answer, Mapping):
        for key in ("choice", "value", "selected", "answer"):
            val = raw_answer.get(key)
            if val is not None:
                return str(val).strip()
        return ""
    return str(raw_answer or "").strip()


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _eligible_actions(context: Mapping[str, Any]) -> set[str]:
    """Offer only handoffs justified by the observed outcome."""
    primary, _ = _deterministic_fallback(context)
    actions = {primary}
    readiness = str(context.get("merge_readiness") or "").strip().upper()
    if readiness in {"BLOCKED_BY_CONFLICTS", "BLOCKED_BY_CHECKS"}:
        # A PR failure may coincide with an actionable host failure.
        environment, _ = _deterministic_fallback({**context, "merge_readiness": ""})
        if DOCTOR_NEXT_ACTIONS[environment]["target_agent"] == "repair-agent":
            actions.add(environment)
    return actions


def _check_prediction(
    raw: Mapping[str, Any], chosen: str, options: Mapping[str, str], model: str
) -> None:
    """Reject failed, stale-model or contradictory predictions."""
    if raw.get("status") not in (None, "proposed", "ok", "completed", "succeeded", "selected"):
        raise UriBusD1Error("decision unavailable")
    if raw.get("error") or raw.get("ok") is False or raw.get("model", model) != model:
        raise UriBusD1Error("invalid decision result")
    if chosen not in options:
        raise UriBusD1Error("decision contradicts observations")
    confidence = raw.get("confidence")
    if confidence is not None and (type(confidence) not in (int, float) or not 0 < confidence <= 1):
        raise UriBusD1Error("invalid decision confidence")
    if "probabilities" not in raw:
        return
    probabilities = raw["probabilities"]
    scores = probabilities.get(_QUESTION_ID) if isinstance(probabilities, Mapping) else None
    if not isinstance(scores, Mapping) or chosen not in scores:
        raise UriBusD1Error("missing decision scores")
    if any(
        key not in options or type(v) not in (int, float) or not 0 <= v <= 1
        for key, v in scores.items()
    ):
        raise UriBusD1Error("invalid decision scores")
    if scores[chosen] <= 0 or any(v >= scores[chosen] for k, v in scores.items() if k != chosen):
        raise UriBusD1Error("ambiguous decision")


def _build_d1_arguments(
    context: Mapping[str, Any],
    *,
    model: str = DEFAULT_MODEL,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    summary = context.get("summary")
    compact = {
        "repository": str(context.get("repository") or ""),
        "pr": context.get("pr"),
        "merge_readiness": str(context.get("merge_readiness") or ""),
        "status": str(context.get("status") or ""),
        "summary": dict(summary) if isinstance(summary, Mapping) else {},
        "findings_count": context.get("findings_count"),
        "error": str(context.get("error") or "")[:300] or None,
    }
    allowed = _eligible_actions(context)
    options = {
        uri: spec["description"] for uri, spec in DOCTOR_NEXT_ACTIONS.items() if uri in allowed
    }
    options["CLARIFY"] = "Insufficient evidence for a specific handoff."
    return {
        "model": model,
        "offline": True,
        "timeout": float(timeout_seconds),
        "state": json.dumps(compact, ensure_ascii=False, separators=(",", ":"))[:1400],
        "questions": [
            {
                "id": _QUESTION_ID,
                "type": "choice",
                "question": "Select the best advisory next step for this doctor-agent diagnostic context.",
                "options": options,
            }
        ],
    }


def _deterministic_fallback(context: Mapping[str, Any]) -> tuple[str, str]:
    readiness = str(context.get("merge_readiness") or "").strip().upper()
    if readiness in {"DRAFT", "BLOCKED_BY_REVIEW"}:
        return "proc://heyasa/ticket/escalate-owner/v1", "fallback_owner_escalation"
    if readiness == "READY_TO_MERGE":
        return "proc://subactor/validator-agent/reconcile/v1", "fallback_pr_ready"
    if readiness in {"BLOCKED_BY_CONFLICTS", "BLOCKED_BY_CHECKS"}:
        return "proc://subactor/resolve-agent/repair-pr/v1", "fallback_pr_repair"
    status = str(context.get("status") or "").strip().lower()
    summary = context.get("summary")
    smap = summary if isinstance(summary, Mapping) else {}
    if (
        status in {"failed", "blocked", "degraded"}
        or (_safe_int(smap.get("critical")) + _safe_int(smap.get("high"))) > 0
    ):
        return "proc://subactor/repair-agent/queue/v1", "fallback_env_findings"
    if status in {"ok", "healthy", "passed"} and not readiness:
        return "proc://subactor/doctor-agent/idle/v1", "fallback_env_healthy"
    return "proc://heyasa/ticket/escalate-owner/v1", "fallback_owner_escalation"
