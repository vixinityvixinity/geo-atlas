"""Which concepts a diagram is ABOUT (deterministic, no model calls).

Every accepted part stays tappable inside the diagram, but the diagram is listed in a concept's panel only when that
concept belongs to the diagram's subject cluster: concepts that are connected to each other through the Atlas itself
(same or sibling taxonomy heading under a non-root ancestor, or a semantic relationship, direct or via a shared neighbour).
A stray label (an "EQUATOR" line on a plate map) is unrelated to the other labels, so it falls outside the cluster.
The cluster that holds main_concept wins unless a strictly larger one exists and the main is isolated; ties keep main.
If main_concept is outside the winning cluster, the effective main becomes its most-linked member (ties: lowest id).
"""
import collections
import json
from pathlib import Path

CORE = Path(__file__).resolve().parents[2] / "03_Atlas_Core/data"


class Graph:
    def __init__(self):
        rd = lambda n: json.loads((CORE / n).read_text("utf-8"))
        self.par, self.rel = collections.defaultdict(set), collections.defaultdict(set)
        for e in rd("navigation.json"):
            self.par[e["child"]].add(e["parent"])
        heads = rd("headings.json")
        for h in heads if isinstance(heads, list) else heads.get("headings", []):
            self.par[h["id"]].add(h["parent"])
            for m in h.get("members", []):
                self.par[m].add(h["id"])
        for r in rd("relationships.json"):
            self.rel[r["from"]].add(r["to"]); self.rel[r["to"]].add(r["from"])
        self._anc = {}

    def anc(self, c):
        if c not in self._anc:
            seen, q = {c}, [c]
            while q:
                x = q.pop()
                for p in self.par.get(x, ()):
                    if p not in seen:
                        seen.add(p); q.append(p)
            self._anc[c] = seen
        return self._anc[c]

    def related(self, a, b):
        if a == b or b in self.rel[a] or self.rel[a] & self.rel[b]:
            return True
        return any(self.par.get(x) for x in self.anc(a) & self.anc(b))  # a shared ancestor that is not a root


def subject_cluster(graph, main, concepts):
    cs = sorted(set(concepts) | {main})
    adj = {c: {d for d in cs if graph.related(c, d)} for c in cs}
    seen, comps = set(), []
    for c in cs:
        if c in seen:
            continue
        comp, q = {c}, [c]
        while q:
            for y in adj[q.pop()]:
                if y not in comp:
                    comp.add(y); q.append(y)
        seen |= comp; comps.append(comp)
    mc = next(c for c in comps if main in c)
    best = max(comps, key=lambda c: (len(c), min(c)))
    keep = mc if len(mc) > 1 or len(mc) >= len(best) else best
    new_main = main if main in keep else max(sorted(keep), key=lambda c: len(adj[c] & keep))
    return sorted(keep), new_main
