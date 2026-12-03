#!/usr/bin/env python3
"""me_gpl.py -- read, check and write library parameters (GPL) of an open Machine Expert project.

Runs OUTSIDE Machine Expert (Python 3) and drives a running Machine Expert MCP (plugin or desktop app) over its REST API,
like me_compare.py.

    python me_gpl.py dump  [-o gpl_project.csv]     # what the project has STORED, per library manager
    python me_gpl.py check <GPL-folder|csv>         # project vs an ME export: what differs
    python me_gpl.py apply <GPL-folder|csv>         # write the export's values into the project
    python me_gpl.py set   "<library>" <NAME> <VALUE> [--manager <path fragment>]

WHY THIS EXISTS
    A GPL parameter sizes arrays and tunes library behaviour, and no code diff shows it. Two facts make
    it easy to get wrong, both measured on a machine project (2026-08-12):

    1. Machine Expert stores only values that DIFFER from the library default. A parameter nobody ever
       set is absent from the project -- and stays absent after a library update that introduces it, so
       the new library's default silently applies. That is how `Gp_uiMaxNumberOfMotors` (8 by default,
       11 on that machine) turned an ARRAY[1..11] into ARRAY[1..8] and produced 20 build errors.
    2. `reference.parameters` therefore enumerates only the stored ones -- 33 where the project really
       holds ~200. Reading a not-yet-stored parameter raises "The given key was not present in the
       dictionary", which looks like "this API cannot see GPLs". It can: WRITING an unknown name works
       and creates the entry, after which it reads back and appears in the native export.

    So: the complete list with defaults comes from ME's own export (Library Manager > Library
    Parameters > export, one CSV per library and parameter list), and writing/verifying is scriptable.
    `check` bridges the two: it tells you which of the exported values the project does NOT hold, which
    is exactly the "is a default silently applying?" question.

ME's CSV format (semicolon-separated, one line per parameter):
    AUT_PD3Control, (Automotion NV);GPL_AUT_PD3Control;Gp_uiMaxNumberOfMotors;UINT;11
    library, (company)              ;GPL list          ;parameter            ;type;value
"""

import argparse
import csv
import glob
import io
import json
import os
import sys
import urllib.error
import urllib.request

PORTS = range(52301, 52321)
RESULT = os.path.join(os.environ.get('TEMP', '.'), 'me_gpl_result.json')


def find_port(port=None):
    for p in ([port] if port else PORTS):
        try:
            with urllib.request.urlopen('http://localhost:%d/' % p, timeout=2) as r:
                if json.loads(r.read().decode()).get('status') == 'OK':
                    return p
        except Exception:
            continue
    raise SystemExit('no Machine Expert MCP (plugin or desktop app) answering on %s -- start Machine Expert with the MCP '
                     'server' % (port or '%d-%d' % (PORTS[0], PORTS[-1])))


def runscript(port, script, timeout=600):
    req = urllib.request.Request('http://localhost:%d/api/runscript' % port,
                                 data=json.dumps({'script': script}).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        raise SystemExit('runscript failed: %s\n%s' % (e, e.read().decode('utf-8', 'replace')[:2000]))


# ---------------------------------------------------------------------------------------------------
# The payload that runs inside ME (IronPython 2.7). Kept as one string with %r-substituted inputs.
# It reports through a JSON file: RunScript does not return _mcp_out (see the MCP feedback folder).
# ---------------------------------------------------------------------------------------------------
PAYLOAD = r'''
import json
LIBMAN_TYPE = 'adb5cb65-8e1d-4a00-b70a-375ea27582f3'
def nm(o):
    try: return o.get_name(False)
    except BaseException: return '?'
def managers(p):
    out = []
    def walk(o, path):
        q = path + '/' + nm(o)
        try:
            if str(o.type) == LIBMAN_TYPE: out.append((q, o))
        except BaseException: pass
        try: kids = list(o.get_children(False))
        except BaseException: kids = []
        for c in kids: walk(c, q)
    for o in p.get_children(False): walk(o, '')
    return sorted(out)
def libname(ref):
    """'AUT_PD3Control, 1.2.2.0 (Automotion NV)' -> 'AUT_PD3Control, (Automotion NV)' (ME's CSV key)."""
    s = str(ref.name)
    if ',' in s and '(' in s:
        return '%s, %s' % (s.split(',')[0].strip(), s[s.index('('):].strip())
    return s
res = {'project': None, 'dirty': None, 'stored': [], 'writes': [], 'errors': []}
p = projects.primary
res['project'] = str(p.path)
res['dirty'] = bool(p.dirty)
# 1. read every stored parameter of every reference of every manager (also the dependencies: a GPL of a
#    transitively referenced library is set on that library's own reference).
seen = set()
def collect(mpath, ref, depth):
    # Key WITHOUT the depth: the same library is reached along several dependency paths, and within one
    # manager it is one and the same item -- keeping the depth in the key listed its parameters once per
    # path (4x for #Analyzation).
    try: key = (mpath, str(ref.name))
    except BaseException: return
    if key in seen or depth > 6: return
    seen.add(key)
    try:
        ps = ref.parameters
        for k in list(ps):
            k = str(k)
            try: v = str(ps[k])
            except BaseException, e: v = '<<%s>>' % e
            res['stored'].append({'manager': mpath, 'library': libname(ref), 'ref': str(ref.name),
                                  'name': k, 'value': v})
    except BaseException, e:
        res['errors'].append('%s :: %s : parameters unreadable: %s' % (mpath, str(ref.name), e))
    try: deps = list(ref.get_dependencies())
    except BaseException: deps = []
    for d in deps: collect(mpath, d, depth + 1)
for mpath, man in managers(p):
    try: refs = list(man.references)
    except BaseException, e:
        res['errors'].append('%s: references unreadable: %s' % (mpath, e)); continue
    for r in refs:
        collect(mpath, r, 0)
# 2. optional writes: [[library_key, name, value, manager_fragment_or_empty], ...]
for w in WRITES:
    lib_key, name, value, mgr_frag = w[0], w[1], w[2], w[3]
    done = 0
    for mpath, man in managers(p):
        if mgr_frag and mgr_frag.lower() not in mpath.lower():
            continue
        targets = []
        def find(ref, depth):
            if depth > 6: return
            try:
                if libname(ref).lower() == lib_key.lower(): targets.append(ref)
            except BaseException: pass
            try: deps = list(ref.get_dependencies())
            except BaseException: deps = []
            for d in deps: find(d, depth + 1)
        try:
            for r in list(man.references): find(r, 0)
        except BaseException: pass
        for ref in targets:
            try:
                ps = ref.parameters
                before = None
                try: before = str(ps[name])
                except BaseException: before = None
                if before == str(value):
                    res['writes'].append({'manager': mpath, 'library': lib_key, 'name': name,
                                          'value': str(value), 'status': 'already set'})
                    done += 1
                    continue
                ps[name] = str(value)
                after = None
                try: after = str(ps[name])
                except BaseException, e: after = '<<readback failed: %s>>' % e
                res['writes'].append({'manager': mpath, 'library': lib_key, 'name': name,
                                      'value': str(value), 'before': before, 'after': after,
                                      'status': 'written' if after == str(value) else 'MISMATCH'})
                done += 1
            except BaseException, e:
                res['writes'].append({'manager': mpath, 'library': lib_key, 'name': name,
                                      'value': str(value), 'status': 'FAILED: %s' % e})
    if done == 0:
        res['writes'].append({'library': lib_key, 'name': name, 'value': str(value),
                              'status': 'library not found in any library manager'})
res['dirty_after'] = bool(p.dirty)
f = open(RESULT_PATH, 'wb')
f.write(json.dumps(res))
f.close()
'''


def talk(port, writes, timeout=600):
    script = ('RESULT_PATH = %r\nWRITES = %r\n%s' % (RESULT, writes, PAYLOAD))
    if os.path.exists(RESULT):
        os.remove(RESULT)
    runscript(port, script, timeout)
    if not os.path.isfile(RESULT):
        raise SystemExit('ME ran but wrote no result file (%s)' % RESULT)
    with io.open(RESULT, encoding='utf-8', errors='replace') as f:
        return json.load(f)


def read_me_csv(path):
    """Parse ME's Library-Parameters export: a folder of CSVs, or one CSV.

    Returns [{'library','list','name','type','value'}]. The library key is 'Name, (Company)', exactly
    as ME writes it, which is also how this script matches references.
    """
    files = []
    if os.path.isdir(path):
        files = sorted(glob.glob(os.path.join(path, '*.csv')))
    elif os.path.isfile(path):
        files = [path]
    if not files:
        raise SystemExit('no CSV found at %s' % path)
    rows = []
    for fn in files:
        with io.open(fn, encoding='utf-8-sig', errors='replace', newline='') as f:
            for row in csv.reader(f, delimiter=';'):
                row = [c.strip() for c in row if c.strip() != '']
                if len(row) < 3:
                    continue
                # library;list;name;type;value  -- type is optional in older exports
                lib, lst, name = row[0], row[1], row[2]
                val = row[-1]
                typ = row[3] if len(row) >= 5 else ''
                rows.append({'library': lib, 'list': lst, 'name': name, 'type': typ, 'value': val,
                             'file': os.path.basename(fn)})
    return rows


def stored_index(data):
    """{(library_lc, name_lc): [(manager, value)]} from what the project has stored."""
    out = {}
    for s in data['stored']:
        out.setdefault((s['library'].lower(), s['name'].lower()), []).append((s['manager'], s['value']))
    return out


def cmd_dump(a, port):
    data = talk(port, [])
    rows = sorted(data['stored'], key=lambda s: (s['manager'], s['library'].lower(), s['name'].lower()))
    out = a.out or 'gpl_stored.csv'
    with io.open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['manager', 'library', 'parameter', 'value'])
        for s in rows:
            w.writerow([s['manager'], s['library'], s['name'], s['value']])
    print('%s: %d stored parameter(s) from %s' % (out, len(rows), data['project']))
    print('NB: only values that differ from the library default are stored. For the complete list with '
          'defaults, export from ME (Library Manager > Library Parameters).')
    for e in data['errors']:
        print('  ! %s' % e)


def cmd_check(a, port):
    want = read_me_csv(a.source)
    data = talk(port, [])
    have = stored_index(data)
    matched = differ = at_default = 0
    lines = []
    for r in want:
        key = (r['library'].lower(), r['name'].lower())
        got = have.get(key)
        if got is None:
            at_default += 1
            if a.verbose:
                lines.append('  default  %-46s %-30s = %-12s (not stored: the library default applies)'
                             % (r['library'], r['name'], r['value']))
            continue
        bad = [(mgr, v) for mgr, v in got if v.strip() != r['value'].strip()]
        if bad:
            differ += 1
            for mgr, v in bad:
                lines.append('  DIFFERS  %-46s %-30s export=%-12s project=%-12s [%s]'
                             % (r['library'], r['name'], r['value'], v, mgr))
        else:
            matched += 1
    print('project: %s (dirty=%s)' % (data['project'], data['dirty']))
    print('export : %d parameter(s) in %s' % (len(want), a.source))
    print('')
    for l in lines:
        print(l)
    if lines:
        print('')
    print('of %d exported parameters: %d stored and equal, %d stored and DIFFERENT, %d not stored'
          % (len(want), matched, differ, at_default))
    print('')
    print('"not stored" is not automatically fine: it means the library DEFAULT applies. If a library '
          'update changes that default, the machine changes without anything changing in the project, '
          'and no project-to-project comparison can see it. To catch that, export before AND after the '
          'update and run: me_gpl.py diff <before-folder> <after-folder>.')
    if differ:
        raise SystemExit(1)


def cmd_diff(a, _port=None):
    """Compare two ME Library-Parameters exports. Offline: this is the only check that catches a changed
    library DEFAULT, because a default is not stored in the project on either side."""
    old = {(r['library'].lower(), r['name'].lower()): r for r in read_me_csv(a.old)}
    new = {(r['library'].lower(), r['name'].lower()): r for r in read_me_csv(a.new)}
    keys = sorted(set(old) | set(new))
    changed = added = removed = 0
    for k in keys:
        o, n = old.get(k), new.get(k)
        if o and n and o['value'].strip() != n['value'].strip():
            changed += 1
            print('  CHANGED  %-46s %-32s %-12s -> %s' % (n['library'], n['name'], o['value'],
                                                          n['value']))
        elif n and not o:
            added += 1
            print('  new      %-46s %-32s = %s' % (n['library'], n['name'], n['value']))
        elif o and not n:
            removed += 1
            print('  gone     %-46s %-32s (was %s)' % (o['library'], o['name'], o['value']))
    print('')
    print('%d parameter(s) compared: %d changed, %d new, %d gone'
          % (len(keys), changed, added, removed))
    if changed:
        print('')
        print('A CHANGED line is what matters: either someone edited it, or the new library ships a '
              'different default. Decide per line, then pin the value you want with '
              '`me_gpl.py apply` (which stores it explicitly, so it can never drift again).')
        raise SystemExit(1)


def cmd_apply(a, port):
    want = read_me_csv(a.source)
    if a.only:
        want = [r for r in want if a.only.lower() in r['name'].lower()]
    writes = [[r['library'], r['name'], r['value'], a.manager or ''] for r in want]
    if not writes:
        raise SystemExit('nothing to write')
    print('writing %d parameter(s) into the open project...' % len(writes), flush=True)
    data = talk(port, writes, timeout=a.timeout)
    bad = 0
    for w in data['writes']:
        st = w.get('status', '?')
        if st not in ('written', 'already set'):
            bad += 1
        print('  %-12s %-46s %-30s = %s%s'
              % (st, w.get('library', ''), w.get('name', ''), w.get('value', ''),
                 '' if st in ('written', 'already set') else '   <-- check this'))
    print('')
    print('project %s, dirty=%s (nothing is saved -- save in ME when the result is what you want)'
          % (data['project'], data.get('dirty_after')))
    if bad:
        raise SystemExit(1)


def cmd_set(a, port):
    data = talk(port, [[a.library, a.name, a.value, a.manager or '']])
    for w in data['writes']:
        print('  %-12s %-46s %-30s = %s' % (w.get('status', '?'), w.get('library', ''),
                                            w.get('name', ''), w.get('value', '')))
    print('dirty=%s (not saved)' % data.get('dirty_after'))


def main():
    # --port/--timeout are declared on BOTH the main parser and every subcommand, so that
    # `me_gpl.py check <dir> --port 52301` works as well as `me_gpl.py --port 52301 check <dir>`.
    # argparse otherwise accepts only the latter, which is a needless trap.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument('--port', type=int, help='MCP server port (default: probe 52301-52320)')
    common.add_argument('--timeout', type=int, default=600)

    ap = argparse.ArgumentParser(description=__doc__, parents=[common],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)

    d = sub.add_parser('dump', parents=[common],
                       help="write the project's stored GPL values to a CSV")
    d.add_argument('-o', '--out')

    c = sub.add_parser('check', parents=[common],
                       help='compare the project against an ME Library-Parameters export')
    c.add_argument('source', help='the GPL folder ME exported, or a single CSV')
    c.add_argument('-v', '--verbose', action='store_true',
                   help='also list the parameters that are not stored (the default applies)')

    df = sub.add_parser('diff', parents=[common],
                        help='compare two ME exports (before/after a library update) -- offline')
    df.add_argument('old', help='the GPL folder exported BEFORE')
    df.add_argument('new', help='the GPL folder exported AFTER')

    ap_ = sub.add_parser('apply', parents=[common],
                         help='write an export back into the project (and verify each value)')
    ap_.add_argument('source', help='the GPL folder ME exported, or a single CSV')
    ap_.add_argument('--only', help='only parameters whose name contains this text')
    ap_.add_argument('--manager', help='only library managers whose path contains this text '
                                       '(e.g. the controller name)')

    s = sub.add_parser('set', parents=[common], help='set one parameter')
    s.add_argument('library', help="library key as ME writes it: 'AUT_PD3Control, (Automotion NV)'")
    s.add_argument('name')
    s.add_argument('value')
    s.add_argument('--manager')

    a = ap.parse_args()
    if a.cmd == 'diff':
        cmd_diff(a)          # offline: no Machine Expert needed
        return
    port = find_port(a.port)
    {'dump': cmd_dump, 'check': cmd_check, 'apply': cmd_apply, 'set': cmd_set}[a.cmd](a, port)


if __name__ == '__main__':
    main()
