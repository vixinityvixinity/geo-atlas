"""Build quarantine and eligible ingestion inputs for the Fact Audit QC pass (issue 3).

Usage (from the workspace root):
  python -B -X utf8 08_Tools/factual-audit-claude-qc-eligible.py DISPUTES.json

DISPUTES.json: {"claim_id": "reason", ...} from the independent re-read (may be {}).
Writes new files only (refuses to overwrite):
  08_Tools/factual-audit-claude-qc-quarantine.json
  08_Tools/factual-audit-claude-qc-eligible-claims.json
  08_Tools/factual-audit-claude-qc-eligible-verifications.json
  08_Tools/factual-audit-claude-qc-eligible-verdicts.json
Stops (exit 1) on any hash or provenance mismatch.
"""
import hashlib, json, sys
from pathlib import Path

T = Path('08_Tools')
BATCHES = [('batch1', 'factual-audit-supported-2026-12-02.scan-checked.json', 'factual-audit-supported-2026-12-02.verifications.json',
            'factual-audit-claude-supported-scan-checked.verdicts.json')] + [
    (f'batch2-g{n}', f'factual-audit-claude-batch2-g{n}.scan-checked.json', f'factual-audit-claude-batch2-g{n}.verifications.json',
     f'factual-audit-claude-batch2-g{n}.verdicts.json') for n in range(1, 9)]
load = lambda name: json.loads((T / name).read_text(encoding='utf-8'))
claim_hash = lambda c: hashlib.sha256(json.dumps(c, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()
record_hash = lambda r: hashlib.sha256(json.dumps(r, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()


def fail(msg):
    print('STOP:', msg); sys.exit(1)


def main(disputes_path):
    disputes = json.loads(Path(disputes_path).read_text(encoding='utf-8-sig'))
    originals = {c['id']: c for c in load('factual-audit-2026-12-02.review.json')}
    quarantine, claims, verifs, verdicts, chain = {}, [], [], [], {}
    # Null-mapped batch-2 claims never got derivatives; record them from the group transcripts.
    for n in range(1, 9):
        for cid, reason in load(f'factual-audit-claude-batch2-g{n}.transcripts.json')['skipped'].items():
            quarantine[cid] = {'batch': f'batch2-g{n}', 'reason': 'unmapped: ' + reason}
    for batch, cf, vf, df in BATCHES:
        cs, vs, ds = load(cf), {v['claim_id']: v for v in load(vf)}, {d['claim_id']: d for d in load(df)}
        for c in cs:
            cid = c['id']
            if cid not in ds:
                review = c['audit_handoff'].get('concept_review', {})
                quarantine[cid] = {'batch': batch, 'reason': f"no verdict: concept_review {review.get('status')} {review.get('reason', '')}".strip()}
                continue
            if cid in disputes:
                quarantine[cid] = {'batch': batch, 'reason': 'disputed after independent re-read: ' + disputes[cid]}
                continue
            h, v, d = claim_hash(c), vs.get(cid), ds[cid]
            if v is None: fail(f'{cid}: no verification')
            if not (v['claim_sha256'] == d['claim_sha256'] == h): fail(f'{cid}: claim_sha256 mismatch claim={h} verification={v["claim_sha256"]} verdict={d["claim_sha256"]}')
            if d.get('revision') not in (None, v['revision']): fail(f'{cid}: revision mismatch')
            if v.get('status') != 'verified': fail(f'{cid}: verification status {v.get("status")}')
            orig = originals.get(cid)
            if orig is None: fail(f'{cid}: not in factual-audit-2026-12-02.review.json')
            rh, oh = record_hash(c['audit_handoff']['record']), record_hash(orig['audit_handoff']['record'])
            if rh != oh: fail(f'{cid}: audit record hash differs from the original handoff')
            claims.append(c); verifs.append(v); verdicts.append(d)
            chain[cid] = {'batch': batch, 'claim_sha256': h, 'revision': v['revision'], 'audit_record_sha256': rh, 'transcript_reviewer': v['reviewer']}
    for cid in disputes:
        if cid not in quarantine: fail(f'disputed id {cid} not found among verdicts')
    outs = {'quarantine': {'date': '2026-12-05', 'count': len(quarantine), 'claims': quarantine},
            'eligible-claims': claims, 'eligible-verifications': verifs, 'eligible-verdicts': verdicts}
    for name in outs:
        if (T / f'factual-audit-claude-qc-{name}.json').exists(): fail(f'{name} exists')
    for name, data in outs.items():
        (T / f'factual-audit-claude-qc-{name}.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    chain_path = T / 'factual-audit-claude-qc-hash-chain.json'
    if chain_path.exists(): fail('hash chain exists')
    chain_path.write_text(json.dumps(chain, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'eligible': len(claims), 'quarantined': len(quarantine), 'quarantine_ids': sorted(quarantine)}, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1])
