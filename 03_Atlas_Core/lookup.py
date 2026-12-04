"""Resolve canonical or legacy concept identifiers and print an atlas record."""
import argparse,json
from pathlib import Path
from validate import load

def resolve(d, identifier, namespace='viewer-v01'):
    if any(n['id']==identifier for n in d['concepts']):return identifier
    return next((a['concept_id'] for a in d['id_aliases'] if a['namespace']==namespace and a['legacy_id']==identifier),None)

def concept_record(d,identifier):
    cid=resolve(d,identifier)
    if cid is None:raise KeyError(identifier)
    return {'concept':next(n for n in d['concepts'] if n['id']==cid),
            'categories':[m for m in d['memberships'] if m['concept_id']==cid],
            'relationships':[r for r in d['relationships'] if cid in (r['from'],r['to'])],
            'assets':[a for a in d['assets'] if cid in a['nodes']],
            'claims':[c for c in d['claims'] if cid in (c['subject'],c.get('related'))]}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('identifier');p.add_argument('--data',type=Path,default=Path(__file__).parent/'data');a=p.parse_args();print(json.dumps(concept_record(load(a.data),a.identifier),indent=2,ensure_ascii=False))
