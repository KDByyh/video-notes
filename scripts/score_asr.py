"""Score short, manually time-labelled clips. All times are video seconds."""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path


def norm(text):
    s = unicodedata.normalize("NFKC", text).lower().replace("−", "-")
    s = re.sub(r"(?<!\d)\.|\.(?!\d)", "", s)
    return re.sub(r"[^\w.+%‰°℃/±-]|_", "", s)


def edits(a, b):
    # Levenshtein with separate substitution, deletion and insertion counts.
    row = [(0, 0, j) for j in range(len(b)+1)]
    for i, x in enumerate(a, 1):
        prev, row = row, [(0, i, 0)]
        for j, y in enumerate(b, 1):
            if x == y:
                row.append(prev[j-1])
                continue
            s, d, ins = prev[j-1]
            u, v, w = prev[j]
            l, m, n = row[-1]
            row.append(min((s+1,d,ins), (u,v+1,w), (l,m,n+1), key=sum))
    s, d, ins = row[-1]
    return dict(substitutions=s, deletions=d, insertions=ins,
                reference_chars=len(a), cer=(s+d+ins)/len(a) if a else None)


def validate(rows):
    last = 0
    for r in rows:
        if not (last <= r['start'] < r['end'] and isinstance(r['text'], str)):
            raise ValueError('时间段无效或重叠')
        last = r['end']


def score(ref, diag):
    validate(ref)
    segs = diag['segments']
    expected = ''.join(norm(r['text']) for r in ref)
    before = ''.join(norm(s['raw']) for s in segs)
    after = ''.join(norm(s['text']) for s in segs)
    rows, repeats, gaps = [], [], []
    previous = ''
    for i, s in enumerate(segs):
        actual = norm(s['raw'])
        if actual and actual == previous and before.count(actual) > expected.count(actual):
            repeats.append(i)
        elif any(expected.count(m[1]) < m[0].count(m[1])
                 for m in re.finditer(r'(.{1,32}?)\1{2,}',actual)):
            repeats.append(i)
        previous = actual

    for r in ref:
        start, end = r['start'], r['end']
        nearby = [s for s in segs if s['start'] < end and s['end'] > start]
        raw = ''.join(s['raw'] for s in nearby)
        post = ''.join(s['text'] for s in nearby)
        want = norm(r['text'])
        if not want:
            status = 'silence' if not nearby else 'check_silence'
        elif not nearby:
            status = 'miss'
        elif want in norm(raw):
            status = 'hit'
        else:
            status = 'review'
        if status == 'miss':
            if gaps and gaps[-1][1] == start:
                gaps[-1][1] = end
            else:
                gaps.append([start,end])
        terms = r.get('numbers', []) + r.get('negations', [])
        missing = [t for t in terms if norm(t) not in norm(raw) or norm(t) not in norm(post)]
        rows.append(dict(reference=r, raw=raw, text=post, changed=raw != post,
                         status=status, post_hit=bool(want and want in norm(post)),
                         missing_terms=missing))
    keys = [r for r in rows if r['reference'].get('key')]
    longest = max(gaps, key=lambda g:g[1]-g[0], default=None)
    return dict(run={k:v for k,v in diag.items() if k != 'segments'},
                raw=edits(expected,before), corrected=edits(expected,after),
                key_hits=sum(r['status']=='hit' for r in keys), key_count=len(keys),
                repeat_segments=repeats, longest_miss=longest,
                longest_seconds=longest[1]-longest[0] if longest else 0,
                rows=rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('reference', type=Path)
    ap.add_argument('diagnostics', type=Path)
    a = ap.parse_args()
    try:
        report = score(json.loads(a.reference.read_text(encoding='utf8')),
                       json.loads(a.diagnostics.read_text(encoding='utf8')))
    except (OSError, KeyError, ValueError, TypeError) as e:
        ap.error(str(e))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(bool(report['repeat_segments']) or any(
        r['status'] not in ('hit','silence') or r['missing_terms']
        or (r['status']=='hit' and not r['post_hit']) for r in report['rows']))


if __name__ == '__main__':
    sys.exit(main())
