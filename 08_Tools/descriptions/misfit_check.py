#!/usr/bin/env python3
"""Haiku verdicts on descriptions flagged by misfit_score.py. Resumable; stops at the cap (TGEO_CAP, default 0.30).
Usage: misfit_check.py   (needs ANTHROPIC_API_KEY). Output: 03_Atlas_Core/proposals/misfit-check/{verdicts,usage}.jsonl
Verdicts are suspects for review, never edits to Core."""
import json, os, pathlib, re, sys, time, urllib.request, urllib.error
ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / '03_Atlas_Core/proposals/misfit-check'; OUT.mkdir(parents=True, exist_ok=True)
MODEL, PIN, POUT = 'claude-haiku-5-5', 0.10, 0.50   # $/M tokens, as in compose.py
CAP = float(os.environ.get('TGEO_CAP', '0.30'))
rows = json.load(open(pathlib.Path(__file__).with_name('misfit-candidates.json'), encoding='utf-8'))
vf, uf = OUT / 'verdicts.jsonl', OUT / 'usage.jsonl'
done = {json.loads(l)['id'] for l in open(vf)} if vf.exists() else set()
spent = sum(json.loads(l)['cost'] for l in open(uf)) if uf.exists() else 0.0
PROMPT = """You audit an educational geography atlas. A concept has a description taken from a source page. Decide whether the description is about the SAME sense of the term that the concept has in the atlas, given where it sits.

Concept: {label}
Heading path: {path}
Sibling concepts: {sib}
Linked concepts: {linked}
Description: {desc}

Verdicts: "fits" (right sense, even if general), "wrong_sense" (describes a different meaning of the word, e.g. pure maths/physics/general-language instead of the geographic meaning here), "too_generic" (right topic but ignores the geographic role the concept plays), "unsure".
Reply with JSON only: {{"verdict": "...", "reason": "<=20 words", "suggested_source_topic": "<Wikipedia article that would fit, or empty>"}}"""
for r in rows:
    if r['id'] in done: continue
    if spent >= CAP: print('cap reached', round(spent, 4)); break
    p = PROMPT.format(label=r['label'], path=' > '.join(r['path']) or '(top level)', sib=', '.join(r['siblings']) or '-',
                      linked=', '.join(r['linked']) or '-', desc=r['full'][:900])
    body = json.dumps({'model': MODEL, 'max_tokens': 800, 'messages': [{'role': 'user', 'content': p}]}).encode()
    req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=body, headers={
        'x-api-key': os.environ['ANTHROPIC_API_KEY'], 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
    for a in range(3):
        try:
            j = json.load(urllib.request.urlopen(req, timeout=120)); break
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(2 ** a)
    else:
        sys.exit('API unreachable')
    u = j['usage']; cost = (u['input_tokens'] * PIN + u['output_tokens'] * POUT) / 1e6; spent += cost
    t = ''.join(b.get('text', '') for b in j['content'] if b.get('type') == 'text'); m = re.search(r'\{.*\}', t, re.S)
    try: v = json.loads(m.group(0))
    except Exception: v = {'verdict': 'unsure', 'reason': 'unparseable reply'}
    with open(vf, 'a') as f: f.write(json.dumps({'id': r['id'], 'label': r['label'], 'group': r['group'], 'score': r['score'], **v}) + '\n')
    with open(uf, 'a') as f: f.write(json.dumps({'model': MODEL, 'in': u['input_tokens'], 'out': u['output_tokens'], 'cost': cost}) + '\n')
print('done; spent', round(spent, 4))
