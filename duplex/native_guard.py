"""Offline data functions from guard-agent.zip (guard_agent/d1_advisor.py). No network or execution code."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any


class UriBusD1Error(ValueError):
    pass


DEFAULT_MODEL = "d1:3b"
DEFAULT_TIMEOUT_SECONDS = 12.0
_QUESTION_ID = "guard_next_action"
GUARD_NEXT_ACTIONS = {
    "proc://heyasa/ticket/escalate-owner/v1": {
        "action_class": "C",
        "target_agent": "owner",
        "description": "Security finding or ungranted block proposal requiring explicit founder/owner authorization (never auto-blocks).",
    },
    "proc://subactor/repair-agent/queue/v1": {
        "action_class": "B",
        "target_agent": "repair-agent",
        "description": "Non-protected resource pressure, zombie storm, or runaway process finding suitable for repair queue.",
    },
    "proc://subactor/guard-agent/observe/v1": {
        "action_class": "A",
        "target_agent": "guard-agent",
        "description": "Only skipped-in-use or low-severity observations exist; continue passive hostguard observation.",
    },
    "proc://subactor/guard-agent/idle/v1": {
        "action_class": "A",
        "target_agent": "guard-agent",
        "description": "Clean observe cycle with zero tickets and zero block proposals.",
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


def _summarize_cycle(cycle: Mapping[str, Any]) -> dict[str, Any]:
    tickets = list(cycle.get("tickets") or ())
    proposals = list(cycle.get("blockProposals") or ())
    observations = list(cycle.get("observations") or ())
    notifications = list(cycle.get("notifications") or ())
    skipped = list(cycle.get("skippedInUse") or ())
    kinds: list[str] = []
    for entry in (*tickets, *proposals, *observations):
        if isinstance(entry, Mapping):
            kind = str(entry.get("kind") or "").strip()
            if kind and kind not in kinds:
                kinds.append(kind)
    return {
        "policyId": str(cycle.get("policyId") or ""),
        "source": str(cycle.get("source") or ""),
        "counts": {
            "observations": len(observations),
            "tickets": len(tickets),
            "blockProposals": len(proposals),
            "notifications": len(notifications),
            "skippedInUse": len(skipped),
        },
        "top_kinds": kinds[:8],
    }


def _build_d1_arguments(
    cycle: Mapping[str, Any],
    *,
    model: str = DEFAULT_MODEL,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    compact = _summarize_cycle(cycle)
    options = {uri: spec["description"] for uri, spec in GUARD_NEXT_ACTIONS.items()}
    return {
        "model": model,
        "offline": True,
        "timeout": float(timeout_seconds),
        "state": json.dumps(compact, ensure_ascii=False, separators=(",", ":"))[:1400],
        "questions": [
            {
                "id": _QUESTION_ID,
                "type": "choice",
                "question": "Select the best advisory next step for this hostguard observe cycle.",
                "options": options,
            }
        ],
    }
