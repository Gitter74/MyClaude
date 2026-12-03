# me_snapshot_batch.py -- runs INSIDE Machine Expert (IronPython 2.7) via the CodesysServer MCP RunScript tool.
#
# Snapshots a list of project/library files in one go: open -> me_snapshot.py -> close, per entry.
# Verified that projects.open()/close() drives this without raising the "update project" dialog, so a
# whole dossier run does not need one MCP call per step.
#
# Caller must define, before execfile()'ing this script:
#   JOBS     : list of (label, library_path, out_dir)
#   LOG_PATH : where to write the run log
# Optional:
#   SNAPSHOT_PATH : path to me_snapshot.py. Give it and this script works from any location
#                   (a junction, a copy, another machine); without it the R: path below is used.
#
# Sets _RESULTS (list of "label: status" strings). The log carries per-phase seconds, because opening a
# big machine project is the dominant cost and that only becomes visible if it is measured.

import os
import shutil
import time
import traceback

_RESULTS = []


def _same(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


# ME allows exactly ONE primary project per instance: projects.open() raises
#   SystemError: A primary project is already open at <path>
# when something is on screen. So park whatever is open, and put it back at the end -- the caller is
# usually borrowing a running ME the user is working in. Refuse when it has unsaved changes: closing a
# dirty project either loses work or pops a modal dialog that hangs the script, and its in-memory state
# would not match the file on disk that the version number refers to.
_RESTORE = None
try:
    _p0 = projects.primary
except Exception:
    _p0 = None
if _p0 is not None:
    _RESTORE = str(_p0.path)
    if _p0.dirty:
        raise SystemError("primary project has unsaved changes, not closing it: %s" % _RESTORE)

# Opening a project is the expensive step (tens of seconds on a machine project). If one of the jobs IS
# the project already on screen, do that one first on the open instance and skip its open AND its close.
_QUEUE = []
for _job in JOBS:
    _reuse = _RESTORE is not None and _same(_job[1], _RESTORE)
    _QUEUE.append((_job[0], _job[1], _job[2], _reuse))
_QUEUE.sort(key=lambda j: not j[3])     # reuse job (if any) first, order of the rest preserved

_parked = False
for _label, _path, _out, _reuse in _QUEUE:
    _proj = None
    _t0 = time.time()
    try:
        if os.path.isdir(_out):
            shutil.rmtree(_out)
        if _reuse:
            _proj = _p0
            _RESULTS.append("(reusing already-open %s -- no open/close)" % os.path.basename(_path))
        else:
            # Park the user's project at the last possible moment, so a reuse job can still use it.
            if not _parked and _p0 is not None:
                _p0.close()
                _parked = True
                _RESULTS.append("(parked open project %s)" % os.path.basename(_RESTORE))
            _proj = projects.open(_path)
        _t_open = time.time()
        OUT_DIR = _out
        # Snapshot the project we just opened, not projects.primary: with another project already open
        # in the instance, primary may still be that one.
        PROJ = _proj
        execfile(globals().get('SNAPSHOT_PATH', None) or
                 os.path.expandvars(
                     r"%USERPROFILE%\.claude\skills\Team-Codesys--tools\scripts\version-compare\me_snapshot.py"))
        _t_snap = time.time()
        _RESULTS.append("%s: OK objects=%s notes=%s | open %.1fs, snapshot %.1fs"
                        % (_label, _COUNT, len(_NOTES), _t_open - _t0, _t_snap - _t_open))
        for _n in _NOTES:
            if _n.startswith('timing:'):
                _RESULTS.append("    %s" % _n)
    except Exception:
        _RESULTS.append("%s: FAILED\n%s" % (_label, traceback.format_exc()))
    finally:
        # Always close, otherwise the next open() inherits a half-open project. Except the reused one:
        # that is the user's project, and closing it here would only mean reopening it at the end.
        try:
            if _proj is not None and not _reuse:
                _t = time.time()
                _proj.close()
                _RESULTS.append("    close %.1fs" % (time.time() - _t))
        except Exception:
            _RESULTS.append("%s: close failed: %s" % (_label, traceback.format_exc()))

if _parked and _RESTORE is not None:
    try:
        _t = time.time()
        projects.open(_RESTORE)
        _RESULTS.append("(restored %s in %.1fs)" % (os.path.basename(_RESTORE), time.time() - _t))
    except Exception:
        _RESULTS.append("(restore FAILED for %s)\n%s" % (_RESTORE, traceback.format_exc()))

_f = open(LOG_PATH, "w")
_f.write("\n".join(_RESULTS))
_f.close()
