"""Deterministic scan-vs-audit comparison for the Fact Audit QC pass (issue 3).

Usage (from the workspace root):
  python -B -X utf8 08_Tools/factual-audit-claude-qc-compare.py OUT.json

Reads the scan-checked claims that have verdicts (batch 1 supported + batch 2 groups 1-8),
compares each scan excerpt with the audit quote (previous_staged_quote) and original_thai,
and classifies the pair as identical, formatting_only (with the rules that prove it), or
needs_semantic_review (with a character diff). Writes a new file only; never overwrites.
"""
import difflib, json, re, sys, unicodedata
from pathlib import Path

T = Path('08_Tools')
SOURCES = [('batch1', 'factual-audit-supported-2026-12-02.scan-checked.json', 'factual-audit-claude-supported-scan-checked.verdicts.json')] + [
    (f'batch2-g{n}', f'factual-audit-claude-batch2-g{n}.scan-checked.json', f'factual-audit-claude-batch2-g{n}.verdicts.json') for n in range(1, 9)]
DASHES = re.compile('[‐‑‒–—−]')
QUOTES = re.compile('[“”„‟"‘’\']')
RULES = [  # applied cumulatively, in this order
    ('unicode_nfc', lambda s: unicodedata.normalize('NFC', s)),
    ('whitespace', lambda s: re.sub(r'\s+', '', s)),          # Thai line joins and space before ๆ
    ('case', str.casefold),
    ('dash_hyphen', lambda s: DASHES.sub('-', s)),
    ('quotation_marks', lambda s: QUOTES.sub('', s)),
]


def steps(s):
    out = [s]
    for _, f in RULES:
        out.append(f(out[-1]))
    return out


def norm(s, rules):
    for name, f in RULES:
        if name in rules:
            s = f(s)
    return s


def match(scan, audit, rules):
    """Return the ellipsis rule needed (or '') if scan matches audit under rules, else None."""
    s = norm(scan, rules)
    if '…' not in audit or '…' in scan:
        return '' if s == norm(audit, rules) else None
    segs = [norm(p, rules) for p in audit.split('…')]
    pos, spans = 0, []
    for seg in segs:  # audit elided text that the scan prints: segments must occur in order
        k = s.find(seg, pos)
        if k < 0:
            return None
        spans.append(k); pos = k + len(seg)
    exact_ends = s.startswith(segs[0]) and s.endswith(segs[-1])
    return 'ellipsis_segments_in_order' if exact_ends else 'audit_segments_in_order_scan_adds_context'


def compare(scan, audit):
    if audit is None:
        return {'class': 'no_reference'}
    if unicodedata.normalize('NFC', scan) == unicodedata.normalize('NFC', audit):
        return {'class': 'identical'}
    allrules = [name for name, _ in RULES]
    for i in range(1, len(RULES) + 1):
        if match(scan, audit, allrules[:i]) is not None:
            needed = allrules[:i]
            for name in list(needed):  # keep only rules whose removal breaks the match
                if name != 'unicode_nfc' and match(scan, audit, [r for r in needed if r != name]) is not None:
                    needed.remove(name)
            ell = match(scan, audit, needed)
            return {'class': 'formatting_only', 'rules': [r for r in needed if r != 'unicode_nfc'] + ([ell] if ell else [])}
    a, s = unicodedata.normalize('NFC', audit), unicodedata.normalize('NFC', scan)
    ops = [{'op': t, 'audit': a[i1:i2], 'scan': s[j1:j2]} for t, i1, i2, j1, j2 in
           difflib.SequenceMatcher(None, a, s, autojunk=False).get_opcodes() if t != 'equal']
    return {'class': 'needs_semantic_review', 'diff': ops}


def main(out):
    out = Path(out)
    assert not out.exists(), f'{out} exists'
    rows = []
    for batch, claims_file, verdicts_file in SOURCES:
        with_verdict = {v['claim_id'] for v in json.loads((T / verdicts_file).read_text(encoding='utf-8'))}
        for c in json.loads((T / claims_file).read_text(encoding='utf-8')):
            if c['id'] not in with_verdict:
                continue
            r = c['audit_handoff']['scan_packet']['record']
            rows.append({'claim_id': c['id'], 'batch': batch, 'scan_excerpt': r['scan_excerpt'],
                         'audit_quote': r['previous_staged_quote'], 'original_thai': r.get('original_thai'),
                         'vs_audit_quote': compare(r['scan_excerpt'], r['previous_staged_quote']),
                         'vs_original_thai': compare(r['scan_excerpt'], r['original_thai']) if r.get('original_thai') else {'class': 'no_reference'}})
    count = lambda key: {k: sum(1 for r in rows if r[key]['class'] == k) for k in ('identical', 'formatting_only', 'needs_semantic_review', 'no_reference')}
    doc = {'date': '2026-12-05', 'script': '08_Tools/factual-audit-claude-qc-compare.py',
           'rules': [name for name, _ in RULES] + ['ellipsis_segments_in_order'],
           'claims': len(rows), 'vs_audit_quote': count('vs_audit_quote'), 'vs_original_thai': count('vs_original_thai'),
           'needs_semantic_review': [r['claim_id'] for r in rows if r['vs_audit_quote']['class'] == 'needs_semantic_review'],
           'rows': rows}
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: doc[k] for k in ('claims', 'vs_audit_quote', 'vs_original_thai', 'needs_semantic_review')}, ensure_ascii=False))
    for r in rows:
        if r['vs_audit_quote']['class'] == 'needs_semantic_review':
            print(r['claim_id'], json.dumps(r['vs_audit_quote']['diff'], ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1])
