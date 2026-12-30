"""Pure wire adapters. No provider, network or tool invocation."""

from duplex.contract import Fault, encode, parse, wire

from .flow import Draft, preview


def select_request(reg, request, node):
    bundle = preview(reg, request)
    for r in bundle["requests"]:
        if r["node"] == node and r["port"]["family"] in {"llm", "slm"}:
            return r
    raise Fault("UNKNOWN_WRITER")


def completion(reg, request, node):
    r = select_request(reg, request, node)
    # A transport contract for an independent provider. No executable instructions.
    return {
        "model": r["port"]["model_ref"],
        "messages": [{"role": "user", "content": encode(r)}],
        "temperature": 0,
        "stream": False,
        "max_tokens": 480,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "draft", "strict": True, "schema": Draft.model_json_schema()},
        },
    }


def decode(reg, request, node, raw):
    r = select_request(reg, request, node)
    if (
        not isinstance(raw, dict)
        or set(raw) - {"id", "object", "created", "model", "choices", "usage", "system_fingerprint"}
        or raw.get("model") != r["port"]["model_ref"]
    ):
        raise Fault("WRITER_VERSION")
    choices = raw.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        raise Fault("WRITER_CHOICES")
    choice = choices[0]
    msg = choice.get("message")
    if (
        choice.get("finish_reason") != "stop"
        or not isinstance(msg, dict)
        or msg.get("role") != "assistant"
        or set(msg) - {"role", "content", "refusal"}
        or msg.get("refusal") is not None
        or not isinstance(msg.get("content"), str)
    ):
        raise Fault("WRITER_OUTPUT")
    d = Draft.model_validate(parse(msg["content"]))
    if d.node != node or d.author != r["author"] or d.request_sha256 != r["request_sha256"]:
        raise Fault("UNBOUND_DRAFT")
    return wire(d)
