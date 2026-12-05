"""Compare independent scan re-reads with the earlier transcripts and the audit quotes (issue 3 QC).

Usage: python -B -X utf8 08_Tools/factual-audit-claude-qc-reread-compare.py READER_RESULTS.json [...] OUT.json

A reading confirms a text when every ellipsis segment of that text occurs, in order, in the reading
after NFC and whitespace/cell-separator removal only (no dash, quote or tone-mark folding), so any
character-level difference is reported. Writes a new file only.
"""
import json, re, sys, unicodedata
from pathlib import Path

strict = lambda s: re.sub(r'[\s|]+', '', unicodedata.normalize('NFC', s))
DASHES = re.compile('[‐-―−]')
loose = lambda s: QUOTES.sub('', DASHES.sub('-', strict(s))).casefold()
QUOTES = re.compile('[“”"‘’\']')


def contained(text, reading, norm):
    r, pos = norm(reading), 0
    for seg in (norm(p) for p in text.split('…')):
        if not seg:
            continue
        k = r.find(seg, pos)
        if k < 0:
            return False
        pos = k + len(seg)
    return True


def main(paths, out):
    out = Path(out)
    assert not out.exists()
    rows = {r['claim_id']: r for r in json.loads(Path('08_Tools/factual-audit-claude-qc-discrepancies.json').read_text(encoding='utf-8'))['rows']}
    results = []
    for p in paths:
        for x in json.loads(Path(p).read_text(encoding='utf-8')):
            r = rows[x['task_id']]
            res = {'claim_id': x['task_id'], 'reader_file': Path(p).name, 'reading': x['text'], 'reader_uncertain': x.get('uncertain')}
            for name, text in (('earlier_transcript', r['scan_excerpt']), ('audit_quote', r['audit_quote'])):
                res[name] = text
                res[name + '_confirmed'] = ('exact' if contained(text, x['text'], strict)
                                            else 'formatting_only' if contained(text, x['text'], loose) else 'no')
            results.append(res)
    doc = {'date': '2026-12-05', 'method': 'independent subagent re-read from scan images only (given scan path, locator and a region hint); deterministic containment check',
           'results': results,
           'transcript_not_confirmed': [r['claim_id'] for r in results if r['earlier_transcript_confirmed'] == 'no'],
           'audit_quote_not_confirmed': [r['claim_id'] for r in results if r['audit_quote_confirmed'] == 'no']}
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for r in results:
        print(r['claim_id'], 'transcript:', r['earlier_transcript_confirmed'], '| audit quote:', r['audit_quote_confirmed'])


if __name__ == '__main__':
    main(sys.argv[1:-1], sys.argv[-1])
