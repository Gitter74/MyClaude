#!/usr/bin/env python3
"""me_compare.py -- one command: two .project/.library files in, one change report out.

Runs OUTSIDE Machine Expert (Python 3). Drives a running Machine Expert MCP (plugin or desktop app) over its REST API
(POST /api/runscript), so no MCP tool calls and no manual open/snapshot/close cycle are needed:

    python me_compare.py 1.0.0.3 1.0.0.4                     # versions, resolved against --dir
    python me_compare.py -d "D:\\...\\ME" 1.0.0.3 1.0.0.4
    python me_compare.py 1.0.0.1 1.0.0.2 1.0.0.3 --out-dir _ChangeReports   # one report per step
    python me_compare.py --old-file old.library --new-file new.library

It snapshots both versions with me_snapshot.py (inside ME) and diffs them with me_report.py (here).

Snapshots are CACHED and reused. A released version file never changes again, so its snapshot is worth
keeping: the second report that involves 1.0.0.4 costs seconds instead of minutes. The cache key covers
the file (path, size, mtime) AND the content of me_snapshot.py + me_snapshot_batch.py, so re-saving a
version or changing what the snapshot dumps invalidates the entry by itself -- there is no stale-cache
trap to remember. `--refresh` forces a fresh snapshot, `--clear-cache` empties the cache first.

The ME instance it borrows must have NO unsaved changes: the snapshot parks whatever project is open
(only one primary project is allowed per instance) and reopens it at the end. It refuses to close a
dirty project rather than risk the user's work. A version that is ALREADY open in ME is snapshotted
on the spot, without an open/close cycle -- opening a machine project is the single most expensive step.
"""

import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BATCH = os.path.join(HERE, 'me_snapshot_batch.py')
SNAPSHOT = os.path.join(HERE, 'me_snapshot.py')
REPORT = os.path.join(HERE, 'me_report.py')

# The MCP server listens on the first free port from this range (ListInstances shows which).
PORTS = range(52301, 52321)


def find_port(port=None):
    for p in ([port] if port else PORTS):
        try:
            with urllib.request.urlopen('http://localhost:%d/' % p, timeout=2) as r:
                if json.loads(r.read().decode()).get('status') == 'OK':
                    return p
        except Exception:
            continue
    raise SystemExit('no Machine Expert MCP (plugin or desktop app) answering on %s -- start Machine Expert with the MCP '
                     'server (ListInstances shows running instances)'
                     % (port or '%d-%d' % (PORTS[0], PORTS[-1])))


def runscript(port, script, timeout):
    """POST a script to ME. Returns the raw response text.

    Note: ME executes on its UI thread, so a big project snapshot blocks the whole instance for
    minutes. That is why the timeout is generous by default.
    """
    req = urllib.request.Request('http://localhost:%d/api/runscript' % port,
                                 data=json.dumps({'script': script}).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        raise SystemExit('runscript failed: %s\n%s' % (e, e.read().decode('utf-8', 'replace')[:2000]))


def resolve(directory, spec):
    """A version ('1.0.0.3'), a file name, or a full path -> one existing project/library file."""
    if os.path.isfile(spec):
        return os.path.abspath(spec)
    cand = [p for pat in ('*%s.project' % spec, '*%s.library' % spec, '%s*' % spec)
            for p in sorted(glob.glob(os.path.join(directory, pat)))
            if p.lower().endswith(('.project', '.library'))]
    seen, uniq = set(), []
    for p in cand:
        if p.lower() not in seen:
            seen.add(p.lower())
            uniq.append(p)
    if not uniq:
        raise SystemExit('no .project/.library in %s matches %r' % (directory, spec))
    if len(uniq) > 1:
        raise SystemExit('%r is ambiguous in %s:\n  %s\nPass --old-file/--new-file.'
                         % (spec, directory, '\n  '.join(os.path.basename(p) for p in uniq)))
    return os.path.abspath(uniq[0])


def tag(path):
    """Short, path-safe label for a version, used for the snapshot directory name."""
    return re.sub(r'[^0-9A-Za-z]', '', os.path.splitext(os.path.basename(path))[0])[-12:] or 'v'


def default_cache_root():
    """Where cached snapshots live.

    Deliberately NOT under %TEMP%: the point of the cache is to survive, and temp cleaners defeat that.
    LOCALAPPDATA is also five characters shorter than %TEMP%, which matters -- object trees are deep and
    me_report.py reads them through plain CPython paths that still stop at MAX_PATH.
    """
    base = os.environ.get('LOCALAPPDATA') or os.path.expanduser('~')
    return os.path.join(base, 'mesnap')


def tool_fingerprint():
    """Hash of the scripts that PRODUCE a snapshot.

    Part of the cache key, so adding a dump (like _tasks.md/_devices.md) invalidates every cached
    snapshot automatically. Content, not mtime: a junction or a copy of the toolchain would otherwise
    look like a different version of it.
    """
    h = hashlib.sha1()
    for p in (SNAPSHOT, BATCH):
        with open(p, 'rb') as f:
            h.update(f.read())
    return h.hexdigest()[:8]


def snapshot_dir(root, path, fp):
    """Cache location for one version: <tag>_<key>, keyed on the file's identity and the toolchain."""
    st = os.stat(path)
    key = hashlib.sha1(('%s|%d|%d|%s' % (os.path.normcase(os.path.abspath(path)), st.st_size,
                                         int(st.st_mtime), fp)).encode()).hexdigest()[:8]
    return os.path.join(root, '%s_%s' % (tag(path), key))


# Written by this script once a snapshot completed. Without it a run that ME aborted half-way would
# leave a directory that looks cached but holds a partial project.
DONE = '_ok'


def is_cached(d):
    return os.path.isfile(os.path.join(d, DONE)) and os.path.isfile(os.path.join(d, '_tree.txt'))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('versions', nargs='*', metavar='VERSION',
                    help='two or more versions, file names or paths, oldest first. With more than two '
                         'you get one report per step and every version is snapshotted only once.')
    ap.add_argument('--old-file'), ap.add_argument('--new-file')
    ap.add_argument('-d', '--dir', default='.', help='folder holding the versions (default: cwd)')
    ap.add_argument('-o', '--out', help='report path (default: <name>_<old>_to_<new>.md in --dir). '
                                        'Only for a single step; use --out-dir for a chain.')
    ap.add_argument('--out-dir', help='where the auto-named reports go (default: --dir)')
    ap.add_argument('--port', type=int, help='MCP server port (default: probe 52301-52320)')
    ap.add_argument('--cache-dir', '--snapshot-root', dest='cache_dir',
                    help='snapshot cache location (default: %%LOCALAPPDATA%%\\mesnap -- keep it SHORT)')
    ap.add_argument('--refresh', action='store_true',
                    help='re-snapshot the given versions even if they are cached')
    ap.add_argument('--clear-cache', action='store_true',
                    help='empty the snapshot cache first (then snapshot what this run needs)')
    ap.add_argument('--keep-snapshots', action='store_true',
                    help=argparse.SUPPRESS)      # snapshots are the cache now: always kept
    ap.add_argument('--reuse-snapshots', action='store_true',
                    help='never contact Machine Expert; fail if a version is not cached')
    ap.add_argument('--full-visu', action='store_true', help='inline the visualisation diffs')
    ap.add_argument('--include-generated', '--include-libinfo', dest='include_generated',
                    action='store_true',
                    help='include the POUs Machine Expert generates from the project properties '
                         '(Library Information, Project Information/GetTextProperty*)')
    ap.add_argument('--timeout', type=int, default=3600, help='seconds to wait for ME (default 3600)')
    a = ap.parse_args()

    specs = list(a.versions)
    if a.old_file or a.new_file:
        if specs:
            ap.error('either positional versions or --old-file/--new-file, not both')
        if not (a.old_file and a.new_file):
            ap.error('--old-file and --new-file go together')
        files = [os.path.abspath(a.old_file), os.path.abspath(a.new_file)]
    else:
        files = [resolve(a.dir, s) for s in specs]
    if len(files) < 2:
        ap.error('give at least two versions (oldest first), or --old-file/--new-file')
    for i in range(1, len(files)):
        if files[i] == files[i - 1]:
            raise SystemExit('two neighbouring versions resolve to the same file: %s' % files[i])
    if a.out and len(files) > 2:
        ap.error('-o takes one report; with a chain of versions use --out-dir')

    root = a.cache_dir or default_cache_root()
    if a.clear_cache:
        shutil.rmtree(root, ignore_errors=True)
        print('cache cleared: %s' % root)
    fp = tool_fingerprint()
    snaps = [snapshot_dir(root, f, fp) for f in files]

    # Only snapshot what is not cached. This is where the minutes go: a released version file never
    # changes, so its snapshot is reusable forever, and a chain that shares versions with an earlier run
    # (1.0.0.4 -> 1.0.0.5 after 1.0.0.3 -> 1.0.0.4) costs one snapshot instead of two.
    todo = [(f, s) for f, s in zip(files, snaps) if a.refresh or not is_cached(s)]
    cached = [os.path.basename(f) for f, s in zip(files, snaps) if (f, s) not in todo]
    if cached:
        print('from cache: %s' % ', '.join(cached))

    if todo and a.reuse_snapshots:
        raise SystemExit('not cached and --reuse-snapshots given: %s'
                         % ', '.join(os.path.basename(f) for f, _ in todo))

    if todo:
        port = find_port(a.port)
        os.makedirs(root, exist_ok=True)
        log = os.path.join(root, 'snapshot.log')
        if os.path.exists(log):
            os.remove(log)
        # One job per version, so a chain snapshots each version once instead of once per step.
        jobs = [(os.path.basename(f), f, s) for f, s in todo]
        # SNAPSHOT_PATH so the batch loads the me_snapshot.py next to THIS file, not the one at the
        # hard-coded R: path -- otherwise running from a junction or a copy silently uses another copy.
        script = ('JOBS = %r\nLOG_PATH = %r\nSNAPSHOT_PATH = %r\nexecfile(%r)\n'
                  % (jobs, log, SNAPSHOT, BATCH))
        print('snapshotting %d version(s) via ME on port %d (minutes each for a big project): %s'
              % (len(jobs), port, ', '.join(j[0] for j in jobs)), flush=True)
        resp = runscript(port, script, a.timeout)
        if not os.path.isfile(log):
            raise SystemExit('ME ran but wrote no log -- response was:\n%s' % resp[:2000])
        text = open(log, encoding='utf-8', errors='replace').read()
        print(text.strip())
        if 'FAILED' in text or 'not closing it' in text:
            raise SystemExit('snapshot failed -- see above')
        for _f, d in todo:
            if os.path.isfile(os.path.join(d, '_tree.txt')):
                open(os.path.join(d, DONE), 'w').close()

    for d, label in zip(snaps, files):
        if not os.path.isfile(os.path.join(d, '_tree.txt')):
            raise SystemExit('no snapshot in %s (for %s)' % (d, os.path.basename(label)))

    outs = []
    for i in range(len(files) - 1):
        old, new = files[i], files[i + 1]
        if a.out:
            out = os.path.abspath(a.out)
        else:
            stem = os.path.splitext(os.path.basename(old))[0]
            name = os.path.splitext(os.path.basename(new))[0]
            # Common case: same project, two versions -> "<project>_<old>_to_<new>.md". The shared
            # prefix is cut back to a separator, so 1.0.0.3 vs 1.0.0.4 does not become "..._1.0.0_3_to_4".
            pre = os.path.commonprefix([stem, name])
            pre = pre[:max(pre.rfind(c) for c in '_- ') + 1]
            out = os.path.join(os.path.abspath(a.out_dir or a.dir),
                               '%s%s_to_%s.md' % (pre, stem[len(pre):] or 'old',
                                                  name[len(pre):] or 'new'))
        if os.path.dirname(out):
            os.makedirs(os.path.dirname(out), exist_ok=True)

        cmd = [sys.executable, REPORT, snaps[i], snaps[i + 1], '-o', out]
        if a.full_visu:
            cmd.append('--full-visu')
        if a.include_generated:
            cmd.append('--include-generated')
        r = subprocess.run(cmd)
        if r.returncode:
            raise SystemExit(r.returncode)
        outs.append(out)

    print('\n'.join(outs))
    # No cleanup: the snapshots ARE the cache. Roughly 7 MB per version of this project; --clear-cache
    # empties it when that ever matters.


if __name__ == '__main__':
    main()
