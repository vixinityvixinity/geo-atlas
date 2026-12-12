#!/usr/bin/env python3
"""Triage and record independent review of the pinned PR 58 dataset."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import unicodedata
from tempfile import NamedTemporaryFile

SNAPSHOT = "e6c99deec4cc077d5cf3c49cdf6673b3b950f1e0"
BLOBS = {
    "manifest": "10ccba52d829b84a7a24b7238b823fcf8aa7392c",
    "claims": "838979d0127f742c76d81fd1ff56cd0427ff2212",
    "concepts": "33292a8dda85b3195b1b973d073d694ca8eaaa3d",
    "scientific_findings": "0b807ea32c228e92282c212bd99361be6b2f8d33",
    "finding_sources": "2f61a542a09375ccdc843c10e1253ed584f153fa",
    "relationships": "32431d96846bf572e2de67e3e5c15ce8038345b5",
    "memberships": "55f8e67aabcd735be92671dc22486e26ece81042",
    "categories": "15fb9fd50e753537fc6c30ffa1cc87130ef48db1",
}
FLAGS = {
    "number": r"\d|[%‰]|\b(?:hundred|thousand|million|billion|degrees|percent|twice)\b",
    "date": r"\b(?:[12]\d{3}|centur(?:y|ies)|millenni[au]m?|BC|BCE|CE|AD)\b",
    "superlative_or_absolute": r"\b(?:largest|smallest|biggest|highest|lowest|longest|shortest|oldest|youngest|first|last|deepest|thickest|thinnest|greatest|fastest|slowest|only|never|always|all|every|entirely|exclusively|exactly)\b",
    "causal": r"\b(?:caus\w+|because|due to|as a result|leads? to|results? (?:in|from)|driv\w+|triggers?|produced by|formed (?:by|when|from)|forms? when|induced|contributes? to|responsible for|creates?|increas\w+|decreas\w+)\b",
    "theory_or_model": r"\b(?:theor(?:y|ies)|hypothes\w+|model of|law of|Malthus\w*|Ravenstein\w*|Wegener\w*|Davisian|determinism|possibilism)\b",
    "classification": r"\b(?:classif\w+|divided into|grouped into|types? of|categories|orders?|standards?|taxonom\w+|Köppen|Koppen|Richter|Saffir|Fujita|Andisols)\b",
    "time_sensitive": r"\b(?:currently|at present|today|recently|modern|latest|contemporary)\b",
}
DEFINITION = re.compile(r"\b(?:is an?|are |refers? to|means?|denotes?|is defined as|consists? of)\b", re.I)
BOOK_ONLY = re.compile(
    r"^(?:(?:the )?textbook (?:gives|labels|uses|names|lists|places)|"
    r"(?:the )?(?:illustration|figure|map|table|chart|diagram|image|photo(?:graph)?|caption)"
    r"(?:\s+\d[\w.()/-]*)?\s+(?:show(?:s|ing)?|illustrat\w+|depict\w+|label\w+|"
    r"plac\w+|present\w+|list\w+|identif\w+|provid\w+|compar\w+|"
    r"display\w+|map\w+|of\b|caption\w+))", re.I)
WRAPPER = re.compile(r"^The textbook (?:presents |states, in a record filed under )([^:]+):\s*", re.I)
TIERS = ("low", "medium", "high")
ESTIMATED_TOKENS = {"low": (100, 250), "medium": (250, 600), "high": (800, 2500)}
VERDICTS = ("supported", "corrected", "wrong", "unsure")
SCOPES = ("scientific_content", "scan_dependent", "mixed")


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_snapshot(path):
    tables = {}
    for name, expected in BLOBS.items():
        data = (path / f"{name}.json").read_bytes()
        actual = sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if actual != expected:
            raise ValueError(f"{name}.json is not from the pinned snapshot: {actual}")
        tables[name] = json.loads(data)
    if (len(tables["claims"]), len(tables["concepts"]), len(tables["scientific_findings"])) != (679, 569, 150):
        raise ValueError("Unexpected snapshot coverage")
    return tables


def classify(row, statement):
    flags = [name for name, pattern in FLAGS.items() if re.search(pattern, statement, re.I)]
    if row.get("reference_date"):
        flags.append("dated_record")
    if row.get("status") in ("flagged", "pending"):
        flags.append("provisional_status")
    scan_candidate = bool(BOOK_ONLY.match(statement))
    if scan_candidate:
        flags.append("scan_dependent_candidate")
    if flags:
        return "high", flags
    if len(statement) <= 230 and DEFINITION.search(statement) and statement.count(";") == 0:
        return "low", []
    return "medium", []


def inventory(tables):
    concepts = {i["id"]: i["label"]["en"] for i in tables["concepts"]}
    topics = {i["id"]: i["label"] for i in tables["categories"]}
    memberships = {
        i["concept_id"]: topics[i["category_id"]]
        for i in tables["memberships"] if i["role"] == "primary"
    }
    connectivity = Counter(v for r in tables["relationships"] for v in (r["from"], r["to"]))
    claim_load = Counter(i["subject"] for i in tables["claims"])
    finding_sources = {i["id"]: i for i in tables["finding_sources"]}
    groups = {}
    for kind, rows in (("claim", tables["claims"]), ("finding", tables["scientific_findings"])):
        for row in sorted(rows, key=lambda i: i["id"]):
            original = row["statement"]
            subject, related = row["subject"], row["related"]
            prefix = WRAPPER.match(original)
            statement = original[prefix.end():] if prefix else original
            concept = prefix.group(1).split(" (", 1)[0] if prefix else concepts[subject]
            tier, flags = classify(row, statement)
            key = digest(json.dumps([kind, subject, related, normalized(original)], ensure_ascii=False))
            group = groups.setdefault(key, {
                "key": key, "kind": kind, "subject": subject, "related": related,
                "concept": concept, "registry_concept": concepts[subject],
                "topic": memberships.get(subject, "Uncategorized"),
                "relationship_degree": connectivity[subject], "concept_claims": claim_load[subject],
                "statement": statement, "risk": tier, "flags": flags,
                "members": [], "reference_finding": False,
            })
            if TIERS.index(tier) > TIERS.index(group["risk"]):
                group["risk"] = tier
            group["flags"] = sorted(set(group["flags"]) | set(flags))
            group["members"].append({
                "id": row["id"], "statement_sha256": digest(original),
                "role": row.get("role"),
                "source_record": row["id"] if kind == "finding" else row.get("source_claim"),
                "source_locations": [
                    {k: evidence.get(k) for k in ("source_id", "pdf_page", "locator")}
                    for evidence in row["evidence"]
                ],
            })
            if kind == "finding":
                source = finding_sources[row["id"]]
                group["reference_finding"] |= row["id"].startswith("FND-")
                group["source_statement"] = source["statement"]
                group["source_leads"] = row["scientific_sources"]
    return groups


def select_pilot(groups):
    candidates = list(groups.values())
    selected = {}

    def take(name, count, predicate, priority=lambda _: 0):
        pool = sorted(
            (g for g in candidates if g["key"] not in selected and predicate(g)),
            key=lambda g: (priority(g), g["key"]),
        )
        topic_counts = Counter()
        for _ in range(min(count, len(pool))):
            group = min(pool, key=lambda g: (topic_counts[g["topic"]], priority(g), g["key"]))
            pool.remove(group)
            selected[group["key"]] = name
            topic_counts[group["topic"]] += 1

    def claim(g):
        return g["kind"] == "claim"

    def evidence(g):
        return any(member["role"] == "evidence" for member in g["members"])

    take("reference-finding", 6, lambda g: g["reference_finding"])
    take("evidence-high", 12, lambda g: evidence(g) and g["risk"] == "high",
         lambda g: "scan_dependent_candidate" in g["flags"])
    take("evidence-other", 6, lambda g: evidence(g) and g["risk"] != "high")
    take("centrality", 12, lambda g: claim(g) and g["relationship_degree"] >= 2,
         lambda g: (-g["relationship_degree"], -g["concept_claims"]))
    take("high-risk", 12, lambda g: claim(g) and g["risk"] == "high",
         lambda g: "scan_dependent_candidate" in g["flags"])
    take("medium-control", 6, lambda g: claim(g) and g["risk"] == "medium")
    take("low-control", 6, lambda g: claim(g) and g["risk"] == "low")
    return selected


def apply_pilot_adjustments(groups, pilot):
    flags = {
        "written_count": r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:types?|ways?|layers?|levels?|groups?|parts?|categories|stages?|steps?|times?)\b",
        "implicit_mechanism": r"\b(?:occurs? when|develops? when|depends? on|responsible for|originates? from|as a consequence|affected by|effects? (?:on|of))\b",
        "caption_shorthand": r"^(?:.{0,70}\b(?:photo(?:graph)?s? of|image of|diagram source|cross.section showing|map of|microscope image)\b|(?:Source|Example)\s*:)",
        "classification_code": r"\b(?:B[WS][hk]?|Af|Am|Aw|C[fsw][abc]|D[fsw][abcd]|ET|EF|c[PTA]|m[PT])\b",
    }
    for key, group in groups.items():
        if key in pilot:
            continue
        for flag, pattern in flags.items():
            match_flags = 0 if flag == "classification_code" else re.I
            if re.search(pattern, group["statement"], match_flags):
                group["flags"].append(flag)
                group["risk"] = "high"


def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent,
                            delete=False) as temp:
        json.dump(data, temp, indent=2, ensure_ascii=False)
        temp.write("\n")
    Path(temp.name).replace(path)


def load_results(review, groups, pending=None):
    results = {}
    references = {}
    batches = [(path, read_json(path)) for path in sorted((review / "checkpoints").glob("*.json"))]
    if pending is not None:
        batches.append(pending)
    for path, batch in batches:
        if batch["snapshot"] != SNAPSHOT:
            raise ValueError(f"Wrong snapshot in {path}")
        for alias, ref in batch["references"].items():
            if alias in references and references[alias] != ref:
                raise ValueError(f"Inconsistent reference {alias}")
            if not ref["url"].startswith(("https://", "http://")) or not ref["title"]:
                raise ValueError(f"Invalid reference {alias}")
            references[alias] = ref
        for item in batch["results"]:
            group = groups[item["group_key"]]
            if item["statement_hashes"] != [m["statement_sha256"] for m in group["members"]]:
                raise ValueError(f"Stale checkpoint in {path}")
            if group["key"] in results:
                raise ValueError(f"Duplicate judgment for {group['members'][0]['id']}")
            results[group["key"]] = item
    for key, item in results.items():
        group = groups[key]
        if item["verdict"] not in VERDICTS or not item["explanation"]:
            raise ValueError(f"Invalid judgment: {item}")
        if item.get("scope", "scientific_content") not in SCOPES:
            raise ValueError(f"Invalid scope: {item}")
        if set(item["references"]) - references.keys():
            raise ValueError(f"Unknown supporting source: {item}")
        if item["verdict"] == "corrected" and not item["corrected_statement"]:
            raise ValueError(f"Missing corrected wording: {item}")
        requires_source = item["verdict"] in ("corrected", "wrong") or (
            item["verdict"] == "supported" and item["review_risk"] == "high"
        )
        if requires_source and not item["references"]:
            raise ValueError(f"Missing required reference: {item}")
        if TIERS.index(item["review_risk"]) < TIERS.index(group["risk"]):
            raise ValueError(f"Review risk fell below triage risk: {item}")
    return results, references


def record(review, groups, batch_path):
    existing, _ = load_results(review, groups)
    id_index = {member["id"]: group for group in groups.values() for member in group["members"]}
    batch = read_json(batch_path)
    batch["snapshot"] = SNAPSHOT
    for item in batch["results"]:
        identifier = item.pop("id")
        group = id_index[identifier]
        if identifier != group["members"][0]["id"] or group["key"] in existing:
            raise ValueError(f"Not an unreviewed representative ID: {identifier}")
        item["group_key"] = group["key"]
        item["statement_hashes"] = [m["statement_sha256"] for m in group["members"]]
        item.setdefault("review_risk", group["risk"])
        item.setdefault("references", [])
        item.setdefault("corrected_statement", None)
        item.setdefault("scan_status", "not_inspected")
        existing[group["key"]] = item
    path = review / "checkpoints" / batch_path.name
    if path.exists():
        raise FileExistsError(path)
    load_results(review, groups, pending=(path, batch))
    atomic_json(path, batch)


def export(review, groups, results, references, pilot, require_complete=False):
    rows = defaultdict(list)
    for key, group in groups.items():
        if key not in results:
            continue
        result = results[key]
        for member in group["members"]:
            row = {k: v for k, v in member.items() if k != "source_locations"}
            row.update({"reviewed_as": group["members"][0]["id"],
                   "subject": group["subject"], "related": group["related"],
                   "topic": group["topic"], "triage_risk": group["risk"],
                   "triage_flags": group["flags"], "pilot_stratum": pilot.get(key)})
            row.update({k: result[k] for k in ("verdict", "explanation", "references",
                        "corrected_statement", "review_risk", "scan_status")})
            row["scope"] = result.get("scope", "scientific_content")
            if row["scope"] != "scientific_content" or row["verdict"] == "unsure":
                row["source_locations"] = member["source_locations"]
            rows[group["kind"]].append(row)
    population = {kind: sum(len(g["members"]) for g in groups.values() if g["kind"] == kind)
                  for kind in ("claim", "finding")}
    coverage = {}
    for kind, total in population.items():
        counts = Counter(r["verdict"] for r in rows[kind])
        coverage[kind] = {
            "reviewed": len(rows[kind]), "total": total,
            "verdicts": {verdict: counts[verdict] for verdict in VERDICTS},
        }
    complete = all(c["reviewed"] == c["total"] for c in coverage.values())
    if require_complete and not complete:
        raise ValueError(f"Review is incomplete: {coverage}")

    def estimate(items):
        return [sum(ESTIMATED_TOKENS[g["risk"]][i] for g in items) for i in (0, 1)]

    pilot_results = [results[k] for k in pilot if k in results]
    pilot_counts = Counter(result["verdict"] for result in pilot_results)
    atomic_json(review / "independent-claim-review-codex.json", {
        "snapshot": SNAPSHOT, "complete": complete, "snapshot_concepts": 569,
        "hash_algorithm": "SHA-256 of original UTF-8 statement", "coverage": coverage,
        "unique_claim_groups": sum(g["kind"] == "claim" for g in groups.values()),
        "unique_finding_groups": sum(g["kind"] == "finding" for g in groups.values()),
        "checkpoint_batches": len(list((review / "checkpoints").glob("*.json"))),
        "pilot": {"selected_groups": len(pilot), "reviewed_groups": len(pilot_results),
                  "strata": dict(Counter(pilot.values())),
                  "verdicts": {verdict: pilot_counts[verdict] for verdict in VERDICTS}},
        "usage": {
            "actual_chatgpt_tokens": None,
            "claim_budget_estimate_tokens": estimate([g for g in groups.values() if g["kind"] == "claim"]),
            "pilot_budget_estimate_tokens": estimate([groups[k] for k in pilot]),
            "estimation_basis_tokens_per_group": ESTIMATED_TOKENS,
            "estimate_excludes": "variable reasoning and tool overhead; claim estimate also excludes findings",
        },
        "references": references, "claims": sorted(rows["claim"], key=lambda r: r["id"]),
        "scientific_findings": sorted(rows["finding"], key=lambda r: r["id"]),
    })
    return coverage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="Pinned snapshot data directory")
    parser.add_argument("--review", type=Path, default=Path("03_Atlas_Core/review"))
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("stats")
    queue = actions.add_parser("queue")
    queue.add_argument("--pilot", action="store_true")
    queue.add_argument("--topic")
    queue.add_argument("--kind", choices=("claim", "finding"))
    queue.add_argument("--risk", choices=TIERS)
    queue.add_argument("--limit", type=int, default=25)
    record_action = actions.add_parser("record")
    record_action.add_argument("batch", type=Path)
    export_action = actions.add_parser("export")
    export_action.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    groups = inventory(read_snapshot(args.data))
    pilot = select_pilot(groups)
    apply_pilot_adjustments(groups, pilot)
    if args.action == "record":
        record(args.review, groups, args.batch)
        return
    results, references = load_results(args.review, groups)
    if args.action == "export":
        print(json.dumps(export(args.review, groups, results, references, pilot,
                                args.require_complete), ensure_ascii=False))
    if args.action == "stats":
        print(json.dumps({
            "groups_by_kind_and_risk": dict(Counter(f"{g['kind']} {g['risk']}" for g in groups.values())),
            "pilot_by_stratum": dict(Counter(pilot.values())),
            "unreviewed_by_topic": dict(Counter(g["topic"] for k, g in groups.items() if k not in results)),
            "reviewed_groups": len(results),
        }, indent=2, ensure_ascii=False))
    if args.action == "queue":
        ordering = list(pilot) if args.pilot else sorted(groups, key=lambda k: (
            groups[k]["kind"], groups[k]["topic"], groups[k]["concept"].casefold(),
            groups[k]["members"][0]["id"],
        ))
        eligible = (groups[k] for k in ordering if k not in results)
        matching = [g for g in eligible if (not args.topic or args.topic.casefold() in g["topic"].casefold())
                    and (not args.kind or g["kind"] == args.kind)
                    and (not args.risk or g["risk"] == args.risk)]
        for g in matching[:args.limit]:
            tags = [g["risk"], pilot.get(g["key"], g["topic"])]
            print(f"{g['members'][0]['id']} | {' / '.join(tags)} | {g['concept']} | {g['statement']}")
            if g["kind"] == "finding":
                print(f"  Original: {g['source_statement']}")
                print("  Leads:", " ".join(s["url"] for s in g["source_leads"]))


if __name__ == "__main__":
    main()
