"""Validate the complete PR 83 decision set and project it without modifying source rows."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
FILE = ROOT / "full83/verdicts.json"
OUTCOMES = ("supported", "corrected", "wrong", "unsure")


def fingerprint(batch, key, subject, statement, quote, url):
    payload = json.dumps([batch, key, subject, statement, quote, url], ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def signature(row, statement):
    return fingerprint(row["batch"], row["id"], row["subject"], statement, row["quote"], row["url"])


def proposal(note):
    """Recover only explicitly delimited edits. The result still needs entailment review."""
    text = re.split(r"\b(?:fix|replacement|corrected(?: statement)?|replace with):\s*",
                    note, flags=re.I)[-1].strip()
    if (text[:1], text[-1:]) in (('"', '"'), ("“", "”"), ("'", "'")):
        text = text[1:-1].strip()
    return text


def changed(old, new):
    # Don't promote formatting-only changes, instructions or blank responses.
    def words(text):
        return " ".join(text.casefold().split()).rstrip(".")
    return (isinstance(new, str) and bool(words(new)) and words(new) != words(old)
            and len(new.split()) <= 22 and new.endswith((".", "!", "?")) and not re.search(
                r"^(?:change|replace|remove|omit|say|use|corrected|rewrite|add|retain|restore|clarify|specify|"
                r"drops?|missing|overstates?|unsupported|too broad|no mention|not in)\b|"
                r"\b(?:quote|excerpt|unsupported|overgeneralized|replacement|wording|should read|"
                r"source says|claim says|claim adds|not stated)\b|[\r\n→]",
                new.strip(), re.I))


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate verdict file key")
    return result


def project(row, decision):
    """Return the admitted text, or None for a drop/hold. Refuse stale evidence."""
    key = row["id"]
    original = row["statement"]
    if decision["input"] != signature(row, original):
        raise ValueError(f"Stale claim or evidence for {key}")
    verdict = decision["verdict"]
    if verdict not in OUTCOMES:
        raise ValueError(f"Invalid outcome for {key}")
    if verdict == "corrected":
        replacement = decision.get("replacement")
        if (not changed(original, replacement) or decision.get("check") != "supported"
                or decision.get("checked_input") != signature(row, replacement)):
            raise ValueError(f"Unverified replacement for {key}")
        return replacement
    if "replacement" in decision:
        raise ValueError(f"Unexpected replacement for {key}")
    if verdict == "supported":
        if decision.get("regression"):
            raise ValueError(f"Known error passed unchanged for {key}")
        return original
    return None


def apply(batches, candidates, path=FILE):
    """Apply only to full-concepts-01. Leave gapfill, core-concepts and producer objects alone."""
    document = json.loads(path.read_bytes(), object_pairs_hook=unique)
    decisions = document["decisions"]
    if document.get("run") != "full-concepts-01" or len(decisions) != 10679:
        raise ValueError("Expected complete PR 83 verdicts")
    known = set(document["regression_ids"])
    if len(known) != 29 or not known <= decisions.keys():
        raise ValueError("Incomplete regression inventory")
    seen = set()
    output = dict(batches)
    for batch in range(1, 8):
        name = f"batch-{batch:02}"
        source = batches[name]
        if source["run"] != document["run"] or source["batch"] != batch:
            raise ValueError(f"Wrong input at {name}")
        projected = []
        for c in source["claims"]:
            key = c["provisional_id"]
            if key in seen or key not in decisions:
                raise ValueError(f"Missing or duplicate claim {key}")
            seen.add(key)
            evidence, = c["evidence"]
            row = dict(batch=batch, id=key, subject=candidates[c["subject"]]["label"]["en"],
                       statement=c["statement"], quote=evidence["quote"], url=evidence["url"])
            result = decisions[key]
            if bool(result.get("regression")) != (key in known):
                raise ValueError(f"Regression mismatch for {key}")
            text = project(row, result)
            if text is None:
                continue
            item = dict(c, statement=text, review_verdict=result["verdict"])
            if text != c["statement"]:
                item["original_statement"] = c["statement"]
            projected.append(item)
        output[name] = dict(source, claims=projected)
    if seen != decisions.keys():
        raise ValueError("Unexpected claims in verdict file")
    return output, decisions
