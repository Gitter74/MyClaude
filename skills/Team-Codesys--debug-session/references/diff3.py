"""3-way compare of three dump_full.py dumps by object path: BASE (common ancestor), OURS, THEIRS.

python diff3.py <base_dir> <ours_dir> <theirs_dir> [--out report.tsv]

Classes per path:
  same            identical in all three
  ours            only OURS changed (THEIRS == BASE)        -> take OURS
  theirs          only THEIRS changed (OURS == BASE)        -> keep THEIRS
  both-same       both changed identically
  CONFLICT        both changed, differently
  add-ours / add-theirs / add-both(-same|-DIFF)
  del-ours / del-theirs / del-both
  del-ours-changed-theirs / del-theirs-changed-ours  (CONFLICT kind)
"""
import sys, os, collections

def load(d):
    m = {}
    with open(os.path.join(d, '_objects.txt'), encoding='utf-8') as f:
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) < 6: continue
            h, kind, tg, g, md5, path = p[:6]
            m[path] = (md5, kind, tg, h)
    return m

def classify(b, o, t):
    if b is None:
        if o and t: return 'add-both-same' if o == t else 'add-both-DIFF'
        return 'add-ours' if o else 'add-theirs'
    if o is None and t is None: return 'del-both'
    if o is None: return 'del-ours' if t == b else 'del-ours-changed-theirs'
    if t is None: return 'del-theirs' if o == b else 'del-theirs-changed-ours'
    if o == b and t == b: return 'same'
    if t == b: return 'ours'
    if o == b: return 'theirs'
    return 'both-same' if o == t else 'CONFLICT'

def main():
    a = sys.argv[1:]
    out = None
    if '--out' in a:
        i = a.index('--out'); out = a[i + 1]; del a[i:i + 2]
    B, O, T = (load(x) for x in a)
    rows = []
    for p in sorted(set(B) | set(O) | set(T)):
        g = lambda m: m[p][0] if p in m else None
        c = classify(g(B), g(O), g(T))
        kind = (O.get(p) or T.get(p) or B.get(p))[1]
        rows.append((c, kind, p))
    cnt = collections.Counter(r[0] for r in rows)
    for k, v in sorted(cnt.items()): print('%-26s %d' % (k, v))
    if out:
        with open(out, 'w', encoding='utf-8') as f:
            for r in rows:
                if r[0] != 'same': f.write('\t'.join(r) + '\n')

if __name__ == '__main__':
    main()
