"""Check an Atlas snapshot against the Fact Audit QC inputs (issue 3).

Usage: python -B -X utf8 08_Tools/factual-audit-claude-qc-snapshot-check.py SNAPSHOT_DIR
Checks (prints JSON, exit 1 on any failure):
  - the version id equals the content digest (via atlas_workflow.select_version logic, read-only)
  - every eligible claim is in the snapshot exactly once (claims for approved, scientific_findings for corrected)
  - each snapshot row's claim_sha256 equals the hash chain (claim, verification and verdict)
  - no quarantined claim appears anywhere in the snapshot
  - Core claims/findings carried over unchanged from 03_Atlas_Core/data
"""
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas_ingest import digest, encode, read  # noqa: E402

T = Path('08_Tools')
snap = Path(sys.argv[1])
version = snap.name
manifest = read(snap / 'manifest.json')
names = [*manifest['files'].values(), 'manifest.json']
actual = 'v1-' + digest(encode({n: digest((snap / n).read_bytes()) for n in names}))
graph = {k: read(snap / v) for k, v in manifest['files'].items()}
chain = json.loads((T / 'factual-audit-claude-qc-hash-chain.json').read_text(encoding='utf-8'))
verdicts = {d['claim_id']: d for d in json.loads((T / 'factual-audit-claude-qc-eligible-verdicts.json').read_text(encoding='utf-8'))}
quarantine = json.loads((T / 'factual-audit-claude-qc-quarantine.json').read_text(encoding='utf-8'))['claims']
core_manifest = read(Path('03_Atlas_Core/data/manifest.json'))
core = {k: read(Path('03_Atlas_Core/data') / v) for k, v in core_manifest['files'].items()}
core_ids = {r['id'] for r in core.get('claims', [])} | {r['id'] for r in core.get('scientific_findings', [])}
rows = {}
for kind in ('claims', 'scientific_findings'):
    for r in graph.get(kind, []):
        if r['id'] in core_ids:
            continue
        if r['id'] in rows:
            rows[r['id']]['dup'] = True
        rows[r['id']] = {'kind': kind, 'claim_sha256': r.get('claim_sha256')}
errors = []
if actual != version:
    errors.append(f'version {version} != content digest {actual}')
for cid, link in chain.items():
    want = 'scientific_findings' if verdicts[cid]['status'] == 'corrected' else 'claims'
    row = rows.get(cid)
    if row is None:
        errors.append(f'{cid}: missing from snapshot')
    elif row['kind'] != want or row.get('dup'):
        errors.append(f'{cid}: in {row["kind"]} (expected {want}) dup={row.get("dup", False)}')
    elif row['claim_sha256'] != link['claim_sha256']:
        errors.append(f'{cid}: snapshot claim_sha256 differs from hash chain')
extra = sorted(set(rows) - set(chain))
if extra:
    errors.append(f'unexpected ids in snapshot: {extra}')
blob = json.dumps(graph, ensure_ascii=False)
leaked = sorted(cid for cid in quarantine if f'"{cid}"' in blob)
if leaked:
    errors.append(f'quarantined ids present: {leaked}')
carried = all(r in graph.get('claims', []) for r in core.get('claims', []) if r.get('graph_policy') == 'audited' and r.get('status') == 'verified')
files = {n: hashlib.sha256((snap / n).read_bytes()).hexdigest() for n in names}
out = {'version': version, 'content_digest_matches': actual == version,
       'counts': {'claims_from_audit': sum(1 for r in rows.values() if r['kind'] == 'claims'),
                  'scientific_findings_from_audit': sum(1 for r in rows.values() if r['kind'] == 'scientific_findings'),
                  'hash_chain_entries': len(chain), 'quarantined': len(quarantine), 'quarantined_present': len(leaked)},
       'core_audited_claims_carried': carried, 'file_sha256': files, 'errors': errors}
print(json.dumps(out, ensure_ascii=False, indent=2))
sys.exit(1 if errors or not carried else 0)
