# Status overview of 00_Tracker.md: open rows per target + consistency checks.
# usage (from the debug folder): python tools\status.py [--target DL-2026-10-15] [--all]
import io, os, re, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATUSES = ['Idea', 'Proposed', 'Agreed', 'InProject', 'Saved', 'Downloaded', 'Verified', 'Done', 'Parked', 'Dropped']
CLOSED = {'Verified', 'Done', 'Dropped'}
TARGET_ORDER = ['decide', 'line', 'verify', 'next-DL', 'template', 'later']

def rows():
    out = []
    for n, l in enumerate(io.open(os.path.join(ROOT, '00_Tracker.md'), encoding='utf-8'), 1):
        c = [x.strip() for x in l.rstrip('\n').split('|')]
        if len(c) < 9 or c[1] in ('ID', '') or set(c[1]) <= set('-'):
            continue
        st = c[4]
        out.append(dict(line=n, id=c[1], what=c[2], plc=c[3], status=st, word=re.split(r'[\s(?]', st)[0],
                        unsure='?' in st.split('(')[0], target=c[5], who=c[6], link=c[7]))
    return out

def main():
    args = sys.argv[1:]
    show_all = '--all' in args
    if not os.path.exists(os.path.join(ROOT, '00_Tracker.md')):
        print('No 00_Tracker.md in %s - an older folder: the open items are in 00_PendingDownload.md,' % ROOT)
        print("the bug lists and the investigations' Open sections. Read those, and offer to migrate (references/tracker.md).")
        sys.exit(2)
    R = rows()
    problems = []
    ids = {}
    for r in R:
        if r['word'] not in STATUSES: problems.append('%s: unknown status "%s"' % (r['id'], r['status']))
        if r['word'] not in CLOSED and r['target'] in ('', '-'): problems.append('%s: open row without a target' % r['id'])
        if r['id'] in ids: problems.append('%s: duplicate ID (lines %d and %d)' % (r['id'], ids[r['id']], r['line']))
        ids[r['id']] = r['line']
        if r['word'] in ('Downloaded',) and r['target'] != 'verify': problems.append('%s: downloaded, target should be verify' % r['id'])
    # every investigation that has an open/fix-plan section should be linked from at least one row
    links = ' '.join(r['link'] for r in R)
    inv = os.path.join(ROOT, 'investigations')
    for f in (sorted(os.listdir(inv)) if os.path.isdir(inv) else []):
        if not f.endswith('.md') or '_reply_' in f: continue
        t = io.open(os.path.join(inv, f), encoding='utf-8').read()
        if re.search(r'^#+ *(Open|Fix plan)', t, re.M) and f not in links:
            problems.append('investigations/%s has an Open/Fix plan section but no tracker row links to it' % f)

    dl = [t for t in sorted(set(r['target'] for r in R)) if t.startswith('DL-')]
    order = dl + TARGET_ORDER + sorted(set(r['target'] for r in R) - set(dl) - set(TARGET_ORDER) - {'-', ''})
    if '--target' in args:
        order = [args[args.index('--target') + 1]]
    for t in order:
        sel = [r for r in R if r['target'] == t and (show_all or r['word'] not in CLOSED)]
        if not sel: continue
        print('\n=== %s (%d)' % (t, len(sel)))
        if t.startswith('DL-'):
            for label, words in (('IN the project', {'Saved', 'InProject'}),
                                 ('NOT YET IN the project', {'Idea', 'Proposed', 'Agreed', 'Parked'})):
                part = [r for r in sel if r['word'] in words]
                if part:
                    print('  -- %s' % label)
                    for r in part: print('   %-5s %-10s %-34s %s' % (r['id'], r['plc'][:10], r['status'][:34], r['what'][:95]))
        else:
            for r in sel: print('  %-5s %-10s %-34s %-9s %s' % (r['id'], r['plc'][:10], r['status'][:34], r['who'][:9], r['what'][:85]))
    unsure = [r for r in R if r['unsure'] and r['word'] not in CLOSED]
    if unsure:
        print('\n=== To confirm by the user (status marked ?) (%d)' % len(unsure))
        for r in unsure: print('  %-5s %-34s %s' % (r['id'], r['status'][:34], r['what'][:90]))
    print('\n=== Checks (%d)' % len(problems))
    for p in problems: print('  ! ' + p)

if __name__ == '__main__':
    main()
