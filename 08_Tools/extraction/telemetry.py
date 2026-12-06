"""Count observed Claude usage independently of whether its output passed validation."""
import json

FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def nonnegative(value):
    return type(value) is int and value >= 0


def usage_fields(value):
    return {key: value[key] for key in FIELDS if isinstance(value, dict) and nonnegative(value.get(key))}


def events(path):
    if path.is_file():
        with path.open("rb") as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    yield row


def observe(events):
    results, turns, limits = [], {}, []
    for event in events:
        if event.get("type") == "result":
            results.append(event)
        elif event.get("type") == "rate_limit_event":
            info = event.get("rate_limit_info")
            if isinstance(info, dict):
                limits.append({key: info[key] for key in ("status", "rateLimitType", "resetsAt", "utilization",
                                                         "isUsingOverage", "overageStatus") if key in info})
        elif event.get("type") == "assistant":
            message = event.get("message")
            if not isinstance(message, dict) or not isinstance(message.get("id"), str) or not message["id"]:
                continue
            # Several stream events can describe the same assistant turn.
            turn = turns.setdefault(message["id"], {})
            for field, value in usage_fields(message.get("usage")).items():
                turn[field] = max(turn.get(field, 0), value)
    final = results[0] if len(results) == 1 else {}
    aggregate = usage_fields(final.get("usage"))
    known = len(aggregate) == len(FIELDS)
    usage = aggregate if known else {
        field: max(aggregate.get(field, 0), sum(turn.get(field, 0) for turn in turns.values()))
        for field in FIELDS
    }
    return {"usage": usage, "usage_known": known, "rate_limits": limits,
            "model_activity": bool(aggregate or any(turns.values())),
            **{key: final[key] for key in ("duration_ms", "duration_api_ms") if nonnegative(final.get(key))}}


def threshold(value, cap, warning=None):
    if value >= cap:
        return "exceeded" if value > cap else "reached"
    approaching = value * 5 >= cap * 4 if warning is None else value >= warning
    return "approaching" if approaching else "below"
