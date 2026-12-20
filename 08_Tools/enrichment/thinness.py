#!/usr/bin/env python3
"""$0 deterministic thinness audit of Core concepts and NAV headings.
Usage: python -B -X utf8 08_Tools/enrichment/thinness.py [--out DIR]
Writes thinness.json (per-record) and thinness-summary.json. No network, no models."""
import json, sys, statistics as st, collections
from pathlib import Path
R = Path(__file__).resolve().parents[2]
D = R/'03_Atlas_Core/data'
def L(n): return json.load(open(D/n, encoding='utf-8'))
out = Path(sys.argv[sys.argv.index('--out')+1]) if '--out' in sys.argv else R/'03_Atlas_Core/enrichment/thinness'
concepts, heads = L('concepts.json'), L('headings.json')
finds = {f['id']: f for f in L('scientific_findings.json')}
claims = L('claims.json'); rels = L('relationships.json')
deg = collections.Counter(); 
for r in rels:
    deg[r['from']] += 1; deg[r['to']] += 1
cl = collections.Counter(c['subject'] for c in claims)
fn = collections.Counter(f['subject'] for f in finds.values())
fn_wiki = collections.Counter(f['subject'] for f in finds.values() if any(s.get('kind') == 'wikipedia' for s in f.get('scientific_sources', [])))
def desc(c):
    if c.get('description'): return c['description'].get('en','') if isinstance(c['description'],dict) else c['description']
    ids = c.get('description_findings') or []
    t = ' '.join(finds[i]['statement'] for i in ids if i in finds)
    return t or c.get('summary') or ''
rows = []
for c in concepts:
    d = desc(c); sent = d.count('. ') + (1 if d else 0)
    r = dict(id=c['id'], label=c['label']['en'], type=c.get('type'), desc_chars=len(d), desc_sentences=sent,
             findings=fn[c['id']], wiki_findings=fn_wiki[c['id']], claims=cl[c['id']], links=deg[c['id']],
             single_model=c.get('review_level') == 'single-model', provisional=bool(c.get('provisional')))
    flags = []
    if r['desc_chars'] == 0: flags.append('no_description')
    elif r['desc_chars'] < 120: flags.append('short_description')
    if r['findings'] + r['claims'] < 2: flags.append('few_findings')
    if r['links'] == 0: flags.append('isolated')
    elif r['links'] < 2: flags.append('one_link')
    r['flags'] = flags; r['thin_score'] = len(flags) + (1 if r['single_model'] else 0)
    rows.append(r)
hrows = [dict(id=h['id'], label=h['label']['en'], parent=h.get('parent'), members=len(h.get('members', [])),
              has_description=bool(h.get('description') or h.get('scope_note')), flags=['no_scope_note'] if not (h.get('description') or h.get('scope_note')) else []) for h in heads]
cnt = collections.Counter(f for r in rows for f in r['flags'])
dc = [r['desc_chars'] for r in rows]
summ = dict(concepts=len(rows), nav_headings=len(hrows), nav_without_scope_note=sum(1 for h in hrows if h['flags']),
            flag_counts=dict(cnt), single_model_share=round(sum(r['single_model'] for r in rows)/len(rows), 3),
            desc_chars=dict(median=st.median(dc), p10=sorted(dc)[len(dc)//10], p90=sorted(dc)[9*len(dc)//10], under300=sum(x < 300 for x in dc)),
            links_hist=dict(collections.Counter(min(r['links'], 5) for r in rows)),
            findings_hist=dict(collections.Counter(min(r['findings']+r['claims'], 6) for r in rows)),
            score_hist=dict(collections.Counter(r['thin_score'] for r in rows)),
            by_type={t: dict(n=n, avg_desc=round(st.mean(r['desc_chars'] for r in rows if r['type'] == t)), avg_links=round(st.mean(r['links'] for r in rows if r['type'] == t), 2)) for t, n in collections.Counter(r['type'] for r in rows).most_common(12)},
            wiki_backed=sum(1 for r in rows if r['wiki_findings'] > 0),
            thinnest=[r['id'] for r in sorted(rows, key=lambda r: (-r['thin_score'], r['desc_chars']))[:25]])
out.mkdir(parents=True, exist_ok=True)
json.dump(dict(concepts=rows, headings=hrows), open(out/'thinness.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(summ, open(out/'thinness-summary.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(summ, indent=1))
