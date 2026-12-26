#!/usr/bin/env python3
"""Rank concept descriptions by how poorly they fit the concept's place in the atlas.

Free, offline: TF-IDF/LSA similarity between a description and the concept's
context (heading path, siblings, linked concepts, label), plus a source-page-title
mismatch feature. It only flags suspects; a person or a paid check decides.
Usage: misfit_score.py [out.json]
"""
import json, re, sys, pathlib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
D = pathlib.Path(__file__).resolve().parents[2] / '03_Atlas_Core/data'
ld = lambda n: json.load(open(D / n, encoding='utf-8'))
C = {c['id']: c for c in ld('concepts.json')}
lab = lambda i: (C[i]['label'].get('en') or '') if i in C else ''
H = ld('headings.json'); R = ld('relationships.json'); Mb = ld('memberships.json')
par, sib, hlab = {}, {}, {}
for h in H:
    hlab[h['id']] = h['label']['en']
    for m in h['members']:
        par.setdefault(m, []).append(h['id'])
    for m in h['members']:
        sib.setdefault(m, set()).update(x for x in h['members'] if x != m)
    if h.get('parent'):
        par.setdefault(h['id'], []).append(h['parent'])
def path(i, d=0):
    out = []
    for p in par.get(i, [])[:2]:
        out.append(hlab.get(p) or lab(p) or '')
        if d < 4: out += path(p, d + 1)
    return out
nb = {}
for r in R:
    nb.setdefault(r['from'], set()).add(r['to']); nb.setdefault(r['to'], set()).add(r['from'])
tok = lambda s: set(re.findall(r'[a-z]{3,}', s.lower()))
ids = [i for i, c in C.items() if (c.get('description') or {}).get('en')]
ctx, desc, tdist = [], [], []
for i in ids:
    c = C[i]
    parts = [lab(i)] * 3 + path(i) * 2 + [lab(x) for x in sib.get(i, [])] + [lab(x) for x in nb.get(i, [])]
    parts += [c.get('summary') or '']
    ctx.append(' '.join(parts)); desc.append(c['description']['en'])
    srcs = c['description'].get('sources', {})
    t = [s.get('title', '') for s in srcs.values() if isinstance(s, dict) and s.get('kind') == 'wikipedia_revision']
    L = tok(lab(i)); 
    tdist.append(1 - max((len(L & tok(x)) / max(1, len(L | tok(x))) for x in t), default=1.0) if t else 0.0)
vec = TfidfVectorizer(stop_words='english', sublinear_tf=True, min_df=2, ngram_range=(1, 1))
vec.fit(ctx + desc)
Xc, Xd = vec.transform(ctx), vec.transform(desc)
svd = TruncatedSVD(150, random_state=0).fit(np.vstack([Xc.toarray(), Xd.toarray()]) if False else __import__('scipy.sparse', fromlist=['vstack']).vstack([Xc, Xd]))
Zc, Zd = svd.transform(Xc), svd.transform(Xd)
n = lambda Z: Z / (np.linalg.norm(Z, axis=1, keepdims=True) + 1e-9)
Zc, Zd = n(Zc), n(Zd)
S = Zd @ Zc.T                         # description i vs context j
own = np.diag(S)
rank = (S > own[:, None]).sum(1) / len(ids)   # fraction of contexts that fit better
z = (own - own.mean()) / own.std()
score = -z + 3 * rank + 1.5 * np.array(tdist)
out = [dict(id=i, label=lab(i), own=float(own[k]), rank=float(rank[k]), title_mismatch=float(tdist[k]),
            score=float(score[k]), path=path(i)[:3], desc=desc[k][:160], full=desc[k],
            siblings=[lab(x) for x in sorted(sib.get(i, []))][:8], linked=[lab(x) for x in sorted(nb.get(i, []))][:8]) for k, i in enumerate(ids)]
out.sort(key=lambda r: -r['score'])
json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else '/tmp/misfit.json', 'w'), indent=1)
import random
random.seed(7)
ctl = random.sample(out[400:], 60)
for r in out[:400]: r['group'] = 'top'
for r in ctl: r['group'] = 'control'
sel = out[:400] + ctl
json.dump(sel, open(pathlib.Path(__file__).with_name('misfit-candidates.json'), 'w'), indent=1)
print(len(out), 'scored;', len(sel), 'selected (400 top + 60 random control)')
