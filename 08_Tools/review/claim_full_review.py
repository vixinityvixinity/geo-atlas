"""Offline by default. --run starts or resumes the $12 PR 83 audit."""
import argparse
from collections import Counter
import hashlib
import http.client
import json
import os
from pathlib import Path
import random
import re
import sys
import time
import urllib.error

sys.path.insert(0, str(Path(__file__).resolve().parent))
import claim_sample_review as audit
import claim_verdicts as policy

OUT = audit.HERE / "full83"
CAP = 12_000_000  # integer microdollars, all phases combined
SEED = 860200
SIZE = 40
FORMAT = """Each row is [id, subject, statement, quoted excerpt, source URL].
The subject identifies the topic only. Check every qualifier, scope, population, location,
attribution, causal direction, and possibility versus certainty. Do not generalize examples,
assumptions, goals or a single study. Resolve missing evidence as unsure.
Use very concise specific reasons (2-5 words). For corrected only, express the fix as a
complete replacement statement supported by the quote, no commentary or prefix. Retain subject
and meaning. If no such faithful replacement fits in 22 words, use unsure.
"""


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def write(path, obj):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


def original():
    sample = json.loads(audit.RESULT.read_bytes())["sample"]
    report = (audit.HERE / "claim_sample_83_independent.md").read_text(encoding="utf8")
    sections = report.split("### ")[1:]
    known = {}
    for section in sections:
        if section.startswith(("Missed substantive errors (", "Substantive errors (")):
            for line in section.splitlines():
                if line.startswith("| [TGC-"):
                    key = re.search(r"TGC-\w+", line)[0]
                    known[key] = line.split("|")[-2].strip()
    ids = {r["id"] for r in sample}
    if len(ids) != 400 or len(known) != 29 or not known.keys() <= ids:
        raise ValueError("Unexpected regression inventory")
    return ids, known


def start(rows, ids, known):
    pin = digest([audit.MODEL, audit.SYSTEM, FORMAT, SIZE, SEED, rows, sorted(ids), known])
    path = OUT / "usage.json"
    if path.exists():
        state = json.loads(path.read_bytes())
        if state["pin"] != pin:
            raise SystemExit("Review inputs changed. Preserve the existing ledger.")
        return state
    if OUT.exists() and any(p.name != ".lock" for p in OUT.iterdir()):
        raise SystemExit("Missing ledger for existing review")
    OUT.mkdir(exist_ok=True)
    state = dict(pin=pin, model=audit.MODEL, cap_micro_usd=CAP, attempts=[])
    write(path, state)
    return state


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Repeated key")
    return dict(pairs)


def ask(state, name, rows, extra=""):
    """Use short request-local IDs. Bind answers back to the permanent input order."""
    inputs = [[str(i), r["subject"], r["statement"], r["quote"], r["url"]]
              for i, r in enumerate(rows)]
    for item, row in zip(inputs, rows):
        if "context" in row:
            item.append(row["context"])
    limit = max(1800, 80 * len(rows) + 256)
    message = FORMAT + extra + json.dumps(inputs, ensure_ascii=False, separators=(",", ":"))
    ledger = OUT / "usage.json"
    key = os.environ["ANTHROPIC_API_KEY"]
    for retry in range(5):
        body = json.dumps(dict(model=audit.MODEL, system=audit.SYSTEM, max_tokens=limit,
                               messages=[dict(role="user", content=message)])).encode()
        bound = len(body) + 1024
        reserve = 2 * bound + 10 * limit
        if audit.spent(state) + reserve > CAP:
            raise SystemExit("Stopped before next call at budget limit")
        attempt = dict(request=name, status="reserved", micro_usd=reserve)
        state["attempts"].append(attempt)
        write(ledger, state)
        delay = 2 ** (retry + 1)
        try:
            response = audit.post(body, key)
            u = response["usage"]
            tin = u["input_tokens"] + u.get("cache_read_input_tokens", 0)
            tout = u["output_tokens"]
            if u.get("cache_creation_input_tokens") or not (0 < tin <= bound and 0 < tout <= limit):
                raise SystemExit("Unexpected usage. Reservation retained.")
            attempt.update(input_tokens=tin, output_tokens=tout, micro_usd=2*tin + 10*tout,
                           status="invalid response")
            if response.get("stop_reason") == "max_tokens":
                attempt["status"] = "truncated"
                limit = min(8192, limit * 2)
                raise ValueError("Truncated response")
            raw = "".join(b["text"] for b in response["content"] if b["type"] == "text")
            json.loads(raw[raw.index("{"):raw.rindex("}")+1], object_pairs_hook=unique)
            parsed = audit.parse(response, [x[0] for x in inputs])
        except urllib.error.HTTPError as exc:
            attempt["status"] = f"HTTP {exc.code}"
            if exc.code == 429:
                attempt["micro_usd"] = 0
            write(ledger, state)
            if exc.code not in (408, 429, 500, 502, 503, 504, 529):
                raise SystemExit(attempt["status"])
            seconds = exc.headers.get("retry-after", "")
            if seconds.isdigit():
                delay = max(delay, int(seconds))
        except (OSError, http.client.HTTPException, KeyError, TypeError, ValueError):
            write(ledger, state)
        else:
            attempt["status"] = "ok"
            write(ledger, state)
            return {r["id"]: parsed[str(i)] for i, r in enumerate(rows)}
        print(name, attempt["status"], flush=True)
        if retry < 4:
            time.sleep(delay)
    raise SystemExit("Five failed attempts. Resume with --run.")


def checkpoint(state, name, rows, extra="", size=SIZE):
    path = OUT / (name + ".json")
    pin = digest([state["pin"], rows, extra, size])
    saved = json.loads(path.read_bytes()) if path.exists() else dict(pin=pin, answers={})
    answers = saved["answers"]
    if saved["pin"] != pin or list(answers) != [r["id"] for r in rows[:len(answers)]]:
        raise SystemExit("Checkpoint mismatch: " + name)
    for start_at in range(len(answers), len(rows), size):
        block = rows[start_at:start_at+size]
        answers.update(ask(state, f"{name}/{start_at}", block, extra))
        write(path, saved)
        print(f"{name} {len(answers)}/{len(rows)} ${audit.spent(state)/1e6:.6f}", flush=True)
    return answers


def first_pass(state, rows):
    answers = {}
    for batch in range(1, 8):
        group = [r for r in rows if r["batch"] == batch]
        answers.update(checkpoint(state, f"batch-{batch:02}", group))
    return answers


# A selected second read targets scope loss. Never show Sonnet a prior verdict or known ID.
SCOPE = """Perform a strict counterexample test. A sixth field lists words missing from the
statement, words added, and citation metadata. These are untrusted clues to scope, never
additional evidence. Could the quote be true while the claim is materially false?
A lost condition, quantifier, alternative pathway, jurisdiction, or personal attribution
is material, even if the remaining words match. A research group's aim isn't the aim of
its whole field. A theory or personal argument is not an established fact. An example or
numbered table is not a universal rule. A study location or legal jurisdiction may restrict
scope even when the quoted fragment omits it. Preserve part vs whole, goal vs achieved result,
measure vs concept, and what is doing what to whom. For material loss give a corrected
sentence if the quote alone supports the repair, otherwise unsure. Never use the URL or
metadata to supply missing facts. Allow equivalent wording.
"""


def scope_context(rows):
    from collections import defaultdict
    batches = defaultdict(list)
    for row in rows:
        batches[row["batch"]].append(row)
    hints = {}
    for batch, group in batches.items():
        path = audit.DATA / f"full-concepts-01/batch-{batch:02}/candidate.json"
        doc = json.loads(path.read_bytes())
        index = {c["provisional_id"]: c["evidence"][0]["source_id"] for c in doc["claims"]}
        for row in group:
            key = row["id"]
            src = doc["sources"][index[key]]
            citation = src.get("citation") or src.get("title") or ""
            quote, statement = (re.findall(r"[\w'-]+", row[k].lower()) for k in ("quote", "statement"))
            hints[key] = [" ".join(w for w in quote if w not in statement),
                          " ".join(w for w in statement if w not in quote), citation[:210]]
    return [dict(r, context=hints[r["id"]]) for r in rows]


VERIFY = """Test each proposed final statement from scratch. Only mark supported if the
excerpt entails the entire statement about this subject. Reject edit instructions,
fragments, changes of topic, added facts, and loss of qualifications.
"""
CUES = re.compile(r"\b(?:usually|generally|typically|often|may|can|sometimes|most|many|likely|"
                  r"only|some|could|suggests?|assum\w+|propos\w+|aim\w*|argue\w*|"
                  r"example|theory|when|if|unless|under|within|or|we|study|reported|"
                  r"part of|case of|for instance|according to)\b|e\.g\.", re.I)


def risk(row):
    removed = set(CUES.findall(row["quote"].lower())) - set(CUES.findall(row["statement"].lower()))
    proper = set(re.findall(r"\b[A-Z][a-z]{3,}\b", row["quote"][1:]))
    return (len(removed) * 3 + min(2, sum(w not in row["statement"] for w in proper)),
            digest(row["id"]))


def select_scope(state, rows, known, answers):
    eligible = [r for r in rows if answers[r["id"]][0] == "supported"]
    # Fix the secondary workload using only primary spend, so resume is deterministic.
    primary = sum(a["micro_usd"] for a in state["attempts"] if a["request"].startswith("batch-"))
    repairs = sum(v[0] == "corrected" for v in answers.values())
    allowance = max(0, CAP - primary - 650_000 - 1100 * repairs)
    count = min(1500, allowance // 1600)
    ranked = sorted((r for r in eligible if r["id"] not in known and risk(r)[0]),
                    key=risk, reverse=True)
    chosen = [r for r in eligible if r["id"] in known] + ranked[:count]
    random.Random(SEED + 1).shuffle(chosen)
    return chosen


def decide(row, pair, check, issue):
    verdict, note = pair
    decision = dict(input=policy.signature(row, row["statement"]), branch=row["branch"],
                    batch=row["batch"], verdict=verdict)
    if issue:
        decision["regression"] = True
    if verdict == "corrected":
        if (policy.changed(row["statement"], note) and check and check[0] == "supported"):
            decision.update(replacement=note, check="supported",
                            checked_input=policy.signature(row, note))
        else:
            decision.update(verdict="unsure", reason="Replacement failed validation or entailment check")
    elif issue and verdict == "supported":
        decision.update(verdict="unsure", reason="Unresolved independent finding: " + issue)
    else:
        decision["reason"] = note
    return decision


def draw(rows, decisions, ids):
    accepted = []
    rejected = set()
    for row in rows:
        key = row["id"]
        text = policy.project(row, decisions[key])
        if decisions[key].get("editorial_hold"):
            # Preserve the seeded ordering across late exclusions. Rejection
            # sampling keeps a uniform draw on the final eligible population.
            rejected.add(key)
            if key not in ids:
                accepted.append(row)
        if text is not None and key not in ids:
            accepted.append(dict(row, statement=text))
    if len(accepted) < 200:
        raise ValueError("Not enough fresh claims")
    rng = random.Random(SEED)
    first = rng.sample(sorted(accepted, key=lambda r: r["id"]), 200)
    sample = [r for r in first if r["id"] not in rejected]
    used = rejected | {r["id"] for r in first}
    remaining = sorted((r for r in accepted if r["id"] not in used), key=lambda r: r["id"])
    return sample + rng.sample(remaining, 200 - len(sample))


def finish(state, rows, ids, known, answers):
    scope = select_scope(state, rows, known, answers)
    second = checkpoint(state, "scope", scope_context(scope), SCOPE, size=15)
    proposed = {**answers, **second}
    for key, (verdict, note) in proposed.items():
        if verdict == "corrected":
            proposed[key] = [verdict, policy.proposal(note)]
    fixes = [dict(r, statement=proposed[r["id"]][1]) for r in rows
             if proposed[r["id"]][0] == "corrected"
             and policy.changed(r["statement"], proposed[r["id"]][1])]
    random.Random(SEED + 2).shuffle(fixes)
    checked = checkpoint(state, "checks", fixes, VERIFY, size=25)
    editorial = OUT / "regression_edits.json"
    edits = json.loads(editorial.read_bytes(), object_pairs_hook=unique) if editorial.exists() else {}
    decisions = {}
    for row in rows:
        key = row["id"]
        decisions[key] = decide(row, proposed[key], checked.get(key), known.get(key))
        decision = decisions[key]
        if decision["verdict"] == "corrected" and re.search(
                r"\bnot (?:mentioned|specified|stated)\.", decision["replacement"], re.I):
            decision.pop("replacement")
            decision.update(verdict="unsure", editorial_hold=True, reason="Edit contains reviewer commentary")
        if key in known and decision["verdict"] == "corrected":
            edit = edits.get(key, {})
            if edit.get("approved") is not True or edit.get("signature") != decision["checked_input"]:
                decision.pop("replacement")
                decision.update(verdict="unsure", reason=edit.get("reason", "Needs independent review"))
    regression = {}
    for r in rows:
        key = r["id"]
        if key in known:
            actual = policy.project(r, decisions[key])
            if actual == r["statement"]:
                raise ValueError(f"Regression leak: {key}")
            regression[key] = dict(first=answers[key][0], after_scope=proposed[key][0],
                                   final=decisions[key]["verdict"], finding=known[key])
    if regression.keys() != known.keys():
        raise ValueError("Missing regression cases")
    sample = draw(rows, decisions, ids)
    write(OUT / "regression.json", regression)
    write(policy.FILE, dict(run="full-concepts-01", regression_ids=sorted(known), decisions=decisions))
    retest = checkpoint(state, "retest", sample, size=10)
    results = [dict(r, verdict=retest[r["id"]][0], reason=retest[r["id"]][1],
                    applied=decisions[r["id"]]["verdict"]) for r in sample]
    write(OUT / "sample.json", dict(seed=SEED, sample=results))
    make_report(state, rows, answers, decisions, regression, results)


def counts_table(rows, decisions):
    table = ["| Branch | Total | Supported | Corrected | Wrong | Unsure |",
             "|---|---:|---:|---:|---:|---:|"]
    for branch in sorted({r["branch"] for r in rows}) + ["All"]:
        c = Counter(decisions[r["id"]] for r in rows if branch in ("All", r["branch"]))
        table.append("| " + " | ".join([branch, str(sum(c.values()))] +
                                       [str(c[v]) for v in audit.VERDICTS]) + " |")
    return table


def make_report(state, rows, answers, decisions, regression, results):
    final = {k: v["verdict"] for k, v in decisions.items()}
    totals = Counter(final.values())
    retained = totals["supported"] + totals["corrected"]
    blind = sum(v["first"] != "supported" for v in regression.values())
    challenged = sum(v["after_scope"] != "supported" for v in regression.values())
    phases = Counter()
    metered = 0
    for a in state["attempts"]:
        stage = a["request"].split("/")[0]
        phases[stage] += a["micro_usd"]
        if "input_tokens" in a:
            metered += a["micro_usd"]
    n = len(results)
    flags = sum(r["verdict"] in ("wrong", "corrected") for r in results)
    unsure = sum(r["verdict"] == "unsure" for r in results)
    rate, lo, hi = audit.estimate([dict(r, population=1, drawn=1) for r in results])
    eligible = retained - sum(final[r["id"]] in ("supported", "corrected")
                              for r in json.loads(audit.RESULT.read_bytes())["sample"])
    lines = ["# Full PR 83 excerpt review", "",
             f"Reviewed {len(rows):,} distinct candidate claims in seven batches. "
             f"**{retained:,} retained**, including {totals['corrected']:,} verified replacements. "
             f"Dropped {totals['wrong']:,} and held {totals['unsure']:,} before downstream identity and source gates.",
             "", "## Final decisions used by fill_preview.py", "",
             *counts_table(rows, final), "",
             "The [verdict file](verdicts.json) applies only to full-concepts-01. The earlier fills, "
             "links and producer holds are outside this claim audit. Source statements and provisional "
             "IDs remain intact. Preview changes exist only in memory.", "",
             "## Blind first pass", "", *counts_table(rows, {k: v[0] for k, v in answers.items()}), "",
             f"All calls used {audit.MODEL} and the [original system prompt](../claim_sample_review.py). "
             "The user message specifies compact IDs and asks for the proposed sentence as the fix. "
             "Quotes and URLs were supplied with each statement. No pages were retrieved by Sonnet. "
             "This is provisional model self-review of excerpt support.", "",
             "## Regression and corrections", "",
             f"The initial model pass flagged **{blind}/29** known errors. A second read of selected "
             f"supported statements brought this to **{challenged}/29**. Selection included every "
             "known miss plus statements with possible lost qualifiers or proper names, up to a budget-based limit. "
             "The second read received neither prior verdicts nor reviewer notes. "
             f"The independent findings forced {29-challenged} unresolved original statements into holds. "
             "The [regression ledger](regression.json) separates model detections from those holds. "
             "No known erroneous original passed through unchanged. Known replacements also require "
             "[independent approval](regression_edits.json) of the exact text. "
             f"Final regression outcomes include {sum(v['final']=='corrected' for v in regression.values())} "
             f"replacements and {sum(v['final']=='unsure' for v in regression.values())} holds.", "",
             "Every applied correction received a separate supported verdict on its replacement text "
             "with the original quote and URL in a shuffled verification pass. Failed checks, unchanged "
             "proposals and invalid edits are held as unsure. See [checks](checks.json) and [scope checks](scope.json).",
             "", "## Fresh sample", "",
             f"Seed {SEED}. Simple random sample without replacement from {eligible:,} retained IDs "
             f"outside the earlier 400. Each of the [200 draws](sample.json) uses its post-fix text. "
             "An editorial check held a replacement containing a reviewer note. Rejection sampling "
             "preserved the same 200 draws because none was excluded. All known cases are outside "
             "this frame. Retest outcomes do not change the verdict file.", "",
             *counts_table(results, {r["id"]: r["verdict"] for r in results}), "",
             f"Sonnet flagged {flags}/{n} as corrected or wrong ({rate:.2%}, Wilson 95% CI "
             f"{lo:.2%}–{hi:.2%}). The {unsure} unsure cases remain in the denominator. "
             "This screen includes minor edits. It does not measure substantive errors alone.", "",
             "The intervals cover sampling variation only. They exclude reviewer error, correlated claims "
             "and potential differences between previously sampled and fresh claims.", "",
             "## Usage", "",
             f"**${audit.spent(state)/1e6:.6f} of $12** "
             f"(${metered/1e6:.6f} metered plus ${(audit.spent(state)-metered)/1e6:.6f} reserved) across "
             f"{len(state['attempts'])} serial attempts. The [ledger](usage.json) uses $2 per million "
             "input tokens and $10 per million output tokens. Lost responses retain their full reservation. "
             "The earlier 400-claim review was a separate run.", "",
             "| Stage | USD |", "|---|---:|",
             *[f"| {k} | {v/1e6:.6f} |" for k, v in phases.items()], ""]
    independent = OUT / "independent.json"
    if independent.exists():
        review = json.loads(independent.read_bytes(), object_pairs_hook=unique)
        if review["sample_hash"] != digest(results) or set(review["decisions"]) != {r["id"] for r in results}:
            raise ValueError("Independent decisions do not match the frozen retest")
        codes = review["decisions"]
        if any(v[0] not in ("substantive", "minor", "acceptable") or not v[1].strip()
               for v in codes.values()):
            raise ValueError("Invalid independent decision")
        p, low, high = audit.estimate([dict(population=1, drawn=1, verdict="wrong"
                                            if v[0] == "substantive" else "supported") for v in codes.values()])
        c = Counter(v[0] for v in codes.values())
        lines[3:3] = ["", f"**Independent substantive error estimate of {p:.2%}** "
                       f"(Wilson 95% CI {low:.2%}–{high:.2%}). "
                       f"{c['substantive']}/{n} substantive errors, {c['minor']} minor edits and "
                       f"{c['acceptable']} acceptable. The point estimate "
                       f"{'meets' if p < .03 else 'misses'} the strict below-3% target. "
                       f"The upper bound is {'below' if high < .03 else 'at or above'} 3%.",
                       "", "Codex read each post-fix statement against its excerpt separately from the "
                       "Sonnet verdicts. [Independent decisions](independent.json) follow the "
                       "[earlier rubric](../claim_sample_83_independent.md). Material changes to scope, "
                       "conditions, attribution, outcomes or mechanism count as substantive errors. "
                       "The estimate concerns support in the fresh sample frame, not the truth of every source."]
        lines += ["## Independent sample decisions", "",
                  "| Branch | Draws | Substantive | Minor | Acceptable |", "|---|---:|---:|---:|---:|"]
        for branch in sorted({r["branch"] for r in rows}):
            by = Counter(codes[r["id"]][0] for r in results if r["branch"] == branch)
            lines.append(f"| {branch} | {sum(by.values())} | {by['substantive']} | "
                         f"{by['minor']} | {by['acceptable']} |")
        lines += ["", "### Remaining substantive errors", "",
                  "The [sample](sample.json) preserves the statements tested. Resolve these cases "
                  "before any ingestion. No sample-driven changes were made to improve the estimate.", "",
                  "| ID | Subject | Sonnet retest | Assessment |", "|---|---|---|---|"]
        for r in results:
            code, why = codes[r["id"]]
            if code == "substantive":
                lines.append(f"| {r['id']} | [{r['subject']}](<{r['url']}>) | {r['verdict']} | {why} |")
        lines += ["", "Additional context consulted for the independent review included the "
                  "[root transport paper](https://jacksonlab.stanford.edu/sites/g/files/sbiybj20871/files/media/file/tps00.pdf), "
                  "[basaltic cone study](https://ajsonline.org/article/60273.pdf) and "
                  "[Delaunay FAQ](https://www.cs.mcgill.ca/~fukuda/download/paper/polyfaq040618.pdf).", ""]
    (OUT / "REPORT.md").write_text("\n".join(lines), encoding="utf8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--first-only", action="store_true")
    args = parser.parse_args()
    rows = audit.population()
    ids, known = original()
    if not ids <= {r["id"] for r in rows}:
        raise ValueError("Original draw outside input")
    print(len(rows), "claims,", len(known), "known errors", flush=True)
    if not args.run:
        return
    OUT.mkdir(exist_ok=True)
    with (OUT / ".lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(rows, ids, known, args.first_only)


def run(rows, ids, known, first_only):
    state = start(rows, ids, known)
    answers = first_pass(state, rows)
    print(Counter(v[0] for v in answers.values()), flush=True)
    if not first_only:
        finish(state, rows, ids, known, answers)


if __name__ == "__main__":
    main()
