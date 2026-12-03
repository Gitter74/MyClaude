# me_snapshot.py -- runs INSIDE Machine Expert (IronPython 2.7) via the CodesysServer MCP RunScript tool.
#
# Dumps the currently open project/library to a normalized text tree, so two snapshots of different
# library versions can be diffed with ordinary text tools (git diff / difflib) -> see me_report.py.
#
# WHY NOT ME's OWN "Project compare":
#   The .library on-disk format stores object names/strings indirectly via per-project integer ids in
#   __shared_data_storage_string_table__ / __shared_data_storage_schema_table__. Those tables are written
#   by the Core assembly and differ between Machine Expert versions (ME2.0 = Core 3.5.16.3,
#   ME2.2.2 = Core 3.5.19.40). Loading both projects into one instance collides on such an id, which
#   surfaces as the opaque dialog:
#       Item has already been added. Key in dictionary: '49'
#   The SCRIPTING OBJECT MODEL is stable across versions, so this snapshot is built on that instead.
#
# Caller must define OUT_DIR before execfile()'ing this script. Sets _COUNT / _NOTES.
#
# Optionally define PROJ = <the project object to snapshot>. Without it, projects.primary is used.
# PROJ matters when another project is already open in the instance (a running ME with a project on
# screen): projects.open() does not reliably make the new project primary, and snapshotting the wrong
# project fails silently -- you get a valid-looking snapshot of the wrong version.
#
# Output layout (all text, newline-normalized, deterministic order -> clean diffs):
#   OUT_DIR/_project.md          title / version / company / namespace / author / released
#   OUT_DIR/_libraries.md        library manager references (placeholder vs fixed, effective version)
#   OUT_DIR/_tree.txt            full object tree with types (catches added/removed/moved objects)
#   OUT_DIR/_tasks.md            task configuration: interval, priority, watchdog, POU calls
#   OUT_DIR/_devices.md          device tree: identification, parameter values, I/O mapping
#   OUT_DIR/<path>/<name>.st     per-object declaration + implementation
#   OUT_DIR/<path>/<name>.visu.xml   native XML for visualisations
#
# _tasks.md / _devices.md exist because SETTINGS ARE NOT CODE: in a machine project, one release changed the
# sercos task from 10 to 25 ms and nothing else, so a snapshot of declarations + implementations alone
# reported "no functional change" for a release that changed the machine's bus cycle.

import os
import re
import time

# Object type GUIDs, harvested from a real library (histogram of obj.type). Unknown types fall back to
# their raw GUID, so an unmapped type still diffs correctly and is visible in the report.
TYPES = {
    '6f9dac99-8de1-4efc-8465-68ac443b7d08': 'POU',
    '2db5746d-d284-4425-9f7f-2663a34b0ebc': 'DUT',
    '738bea1e-99bb-4f04-90bb-a7a567e74e3a': 'Folder',
    'f8a58466-d7f6-439f-bbb8-d4600e41d099': 'Action',
    'f89f7675-27f1-46b3-8abb-b7da8e774ffd': 'Method',
    '5a3b8626-d3e9-4f37-98b5-66420063d91e': 'Property',
    '792f2eb6-721e-4e64-ba20-bc98351056db': 'Accessor',
    'ffbfa93a-b94d-45fc-a329-229860183b1d': 'GVL',
    '6654496c-404d-479a-aad2-8551054e5f1e': 'Interface',
    'f18bec89-9fef-401d-9953-2f11739a6808': 'Visualisation',
    '63784cbb-9ba0-45e6-9d69-babf3f040511': 'TextList',
    '085afe48-c5d8-4ea5-ab0d-b35701fa6009': 'ProjectInformation',
    'adb5cb65-8e1d-4a00-b70a-375ea27582f3': 'LibraryManager',
    '8753fe6f-4a22-4320-8103-e553c4fc8e04': 'ProjectSettings',
    '8e687a04-7ca7-42d3-be06-fcbda676c5ef': 'VisualizationStyle',
    'a56744ff-693f-4597-95f9-0e1c529fffc2': 'ImagePool',
    '9001d745-b9c5-4d77-90b7-b29c3f77a23b': 'ExternalFile',
    # Harvested from a machine project. Without these, ~200 devices and ~20 tasks show up in
    # _tree.txt as bare GUIDs.
    '225bfe47-7336-4dbc-9419-4105a7c831fa': 'Device',
    '639b491f-5557-464c-af91-1471bac9f549': 'Application',
    '40b404f9-e5dc-42c6-907f-c89f4a517386': 'PlcLogic',
    'ae1de277-a207-4a28-9efb-456c06bd52f3': 'TaskConfiguration',
    '98a2708a-9b18-4f31-82ed-a1465b24fa2d': 'Task',
    '413e2a7d-adb1-4d2c-be29-6ae6e4fab820': 'TaskPouCall',
    '4d3fdb8f-ab50-4c35-9d3a-d4bb9bb9a628': 'VisualizationManager',
    '09ecc42e-586d-4a08-932f-5bdcac20bb55': 'RecipeManager',
    '6b3dfb6a-1865-4356-a39b-1fe0ef89651c': 'RecipeDefinition',
    '21d4fe94-4123-4e23-9091-ead220afbd1f': 'SymbolConfiguration',
    '2bef0454-1bd3-412a-ac2c-af0f31dbc40f': 'TextList',
}

VISU_TYPE = 'f18bec89-9fef-401d-9953-2f11739a6808'
LIBMAN_TYPE = 'adb5cb65-8e1d-4a00-b70a-375ea27582f3'

# Objects whose content is environment/profile noise rather than library content.
SKIP_CONTENT = set(['ProjectSettings', 'VisualizationStyle'])

# Skipping the has_textual_declaration/-implementation probe for types that cannot carry ST (devices,
# folders, task calls) was measured and saved NOTHING -- one version went 36.0s -> 37.5s, inside the noise.
# Those two property reads are cheap, so the probe stays: guessing which types have no code would only
# risk losing a declaration that turns out to exist.

_KNOWN = set(TYPES.values())
# Collected during the ONE tree walk in run(): (real path, object) for the settings and library dumps.
# Walking the tree again per dump cost ~17s per version -- the reads are cheap, the traversal is not.
_TASKCFGS, _TASKS, _DEVICES, _LIBMANS = [], [], [], []

_VISU_T = [0.0]   # seconds spent in export_native, accumulated -- see the timing note in run()
_WRITE_T = [0.0]  # seconds spent writing snapshot files

INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_NOTES = []
_PROJ = None  # set by run() -- the project being snapshotted (see PROJ in the header)


def safe(name):
    s = INVALID.sub('_', name or '_').rstrip(' .')
    return s or '_'


def longpath(path):
    """Windows MAX_PATH escape.

    Object trees get deep (e.g. FB_AUT_AXIS_TPL\\Private\\Errorhandling\\SetError.st), and combined with
    the snapshot root they blow past the 260-char limit -> IOError/WindowsError mid-run. The '\\\\?\\'
    prefix lifts that limit. Requires a fully qualified path with backslashes only.
    """
    p = os.path.abspath(path)
    if os.name == 'nt' and not p.startswith('\\\\?\\'):
        return '\\\\?\\' + p.replace('/', '\\')
    return p


def ensure(path):
    if path and not os.path.isdir(longpath(path)):
        os.makedirs(longpath(path))


def write(path, text):
    _t = time.time()
    ensure(os.path.dirname(path))
    f = open(longpath(path), 'wb')
    f.write(text.replace('\r\n', '\n').encode('utf-8'))
    f.close()
    # A machine project writes ~1200 small files. Measured, because "it must be the disk" is exactly the
    # kind of hunch that sends you optimizing the wrong half.
    _WRITE_T[0] += time.time() - _t


def obj_name(o):
    try:
        return o.get_name(False)
    except Exception:
        return '<unnamed>'


def obj_type(o):
    try:
        g = str(o.type)
    except Exception:
        return 'Unknown'
    return TYPES.get(g, g)


def collect(o, kind, path):
    """File the object under tasks/devices for the settings dumps, by TYPE GUID.

    The GUID is free -- obj_type() already read it. The is_* markers are only consulted for a type this
    script does not know, so a project whose devices carry another GUID still works.
    """
    if kind == 'Device':
        _DEVICES.append((path, o))
    elif kind == 'Task':
        _TASKS.append((path, o))
    elif kind == 'TaskConfiguration':
        _TASKCFGS.append((path, o))
    elif kind == 'LibraryManager':
        _LIBMANS.append((path, o))
    elif kind not in _KNOWN:
        if marker(o, 'is_device'):
            _DEVICES.append((path, o))
        elif marker(o, 'is_task_configuration'):
            _TASKCFGS.append((path, o))
        elif marker(o, 'is_task'):
            _TASKS.append((path, o))


def dump_object(o, rel, depth, tree, path=''):
    name = obj_name(o)
    kind = obj_type(o)
    tree.append('%s%s  [%s]' % ('    ' * depth, name, kind))
    path = path + '/' + name
    collect(o, kind, path)

    if kind not in SKIP_CONTENT:
        decl = impl = None
        try:
            if o.has_textual_declaration:
                decl = o.textual_declaration.text
        except Exception, e:
            decl = '(( declaration unavailable: %s ))' % e
        try:
            if o.has_textual_implementation:
                impl = o.textual_implementation.text
        except Exception, e:
            impl = '(( implementation unavailable: %s ))' % e

        if decl is not None or impl is not None:
            parts = ['(* === %s : %s === *)' % (kind, name)]
            if decl is not None:
                parts.append(decl.rstrip())
            if impl is not None:
                parts.append('\n(* --- implementation --- *)')
                parts.append(impl.rstrip())
            write(os.path.join(OUT_DIR, rel, safe(name) + '.st'), '\n'.join(parts) + '\n')

        # Visualisations hold no textual code; native XML is the only way to see their content.
        if kind == 'Visualisation':
            try:
                tgt = os.path.join(OUT_DIR, rel, safe(name) + '.visu.xml')
                ensure(os.path.dirname(tgt))
                _t = time.time()
                _PROJ.export_native([o], tgt)
                _VISU_T[0] += time.time() - _t
            except Exception, e:
                _NOTES.append('visu export failed for %s: %s' % (name, e))

    try:
        kids = list(o.get_children(False))
    except Exception:
        kids = []
    if kids:
        sub = os.path.join(rel, safe(name)) if rel else safe(name)
        # A task's children are its POU calls, whose ORDER is the execution order -- dump_tasks() reads
        # them back from the object, so the sort here only affects _tree.txt, where stability wins.
        for c in sorted(kids, key=obj_name):
            dump_object(c, sub, depth + 1, tree, path)


LIBPARAM_NAME = re.compile(r'<Single Name="Name" Type="string">([A-Za-z_][A-Za-z0-9_]*)</Single>')
# Any *Value element, not a fixed list: integers use LongValue, reals FloatValue, strings StringValue.
# Matching only LongValue/StringValue silently produced '?' for every LREAL parameter -- and worse, the
# search then ran on into the NEXT parameter and reported ITS value, so a float parameter got a wrong
# value that looked plausible. Hence also the hard block boundary in dump_libparams().
LIBPARAM_VAL = re.compile(r'<Single Name="\w*Value"[^>]*>([^<]*)</Single>')


def dump_libparams(mpath, man):
    """Library parameters (GPL) of one Library Manager, read from its NATIVE EXPORT.

    Why not the scripting API: `reference.parameters` is an IScriptLibraryParameters, a plain
    string->string map that enumerates only part of what ME stores -- for a machine project it yielded 33
    parameters where the native export holds 197, and nothing at all for the AUT libraries. The export is
    what ME really saves, so it is the only complete source available offline.

    Note what "complete" means here: ME stores only values that DIFFER from the library's default. A GPL
    nobody ever overrode is absent, and stays absent after a version bump -- so this dump proves that
    overridden values did not change, not that a new library's defaults are right for this machine. For
    that you still need ME's Library Manager > Library Parameters dialog, which shows current AND default.
    """
    rows = []
    tmp = os.path.join(OUT_DIR, '_libparams.tmp')
    try:
        if os.path.isfile(longpath(tmp)):
            os.remove(longpath(tmp))
        _PROJ.export_native([man], tmp)
        f = open(longpath(tmp), 'rb')
        txt = f.read().decode('utf-8', 'replace')
        f.close()
    except Exception, e:
        _NOTES.append('library parameter export failed for %s: %s' % (mpath, e))
        return rows
    try:
        os.remove(longpath(tmp))
    except Exception:
        pass
    # Each parameter's value must be looked for INSIDE its own block: the block ends where the next
    # parameter name starts. A fixed character window would, for a parameter whose value element is not
    # recognized, silently report the next parameter's value.
    marks = [(m.group(1), m.end()) for m in LIBPARAM_NAME.finditer(txt)]
    pairs = []
    for i, (name, start) in enumerate(marks):
        end = marks[i + 1][1] if i + 1 < len(marks) else len(txt)
        v = LIBPARAM_VAL.search(txt, start, end)
        pairs.append((name, v.group(1) if v else '(no value)'))
    if not pairs:
        return rows
    # Sorted and counted: the export's order follows internal storage, which is not stable enough to diff.
    counts = {}
    for n, v in sorted(pairs):
        counts[(n, v)] = counts.get((n, v), 0) + 1
    rows.append('### Library parameters (%d, only values that differ from the library default)'
                % len(pairs))
    rows.append('')
    for (n, v) in sorted(counts):
        c = counts[(n, v)]
        rows.append('- `%s` = %s%s' % (n, v, (' _(x%d)_' % c) if c > 1 else ''))
    rows.append('')
    return rows


def dump_libraries(p):
    """One section per Library Manager, ANYWHERE in the tree.

    A machine project has one manager per controller plus one for the project-wide POU pool -- a
    two-controller project has three. Reading only p.get_children() (as this did until 2026-08-12) reported the project-level
    pool and silently ignored both controllers, so a library updated in one controller did not show up at
    all. The manager path is part of the output, because "AUT_Motion_PD 6.0.1.8 -> 6.0.2.0" is only
    actionable if you know in which controller.
    """
    out = ['# Library manager references', '']
    if not _LIBMANS:
        out.append('_No library manager in this project._')
        return '\n'.join(out) + '\n'
    for mpath, o in sorted(_LIBMANS):
        out.append('## %s' % mpath)
        out.append('')
        # The library PARAMETERS (GPL) of this manager, from the native export -- see dump_libparams().
        # A version bump must never silently change one: they size arrays and tune behaviour, and no code
        # diff would show it.
        for row in dump_libparams(mpath, o):
            out.append(row)
        rows = []
        try:
            refs = list(o.references)
        except Exception, e:
            _NOTES.append('could not read library references of %s: %s' % (mpath, e))
            rows.append('- (( references unreadable: %s ))' % e)
            refs = []
        for r in refs:
            try:
                if r.is_placeholder:
                    # Placeholder: default_resolution is what the library declares, effective_resolution
                    # is what it currently resolves to in THIS project.
                    rows.append('- placeholder `%s` -> default `%s` | effective `%s`%s'
                                % (r.placeholder_name, r.default_resolution, r.effective_resolution,
                                   ' **[redirected]**' if r.is_redirected else ''))
                else:
                    # Fixed reference: only `name` is readable (effective_resolution throws here).
                    rows.append('- fixed `%s`' % r.name)
            except Exception, e:
                rows.append('- (( unreadable reference: %s ))' % e)
        out.extend(sorted(rows))
        out.append('')
    return '\n'.join(out) + '\n'


def dump_info(p):
    lines = ['# Project information', '']
    # The file that was actually snapshotted. Cheap insurance against snapshotting the wrong project
    # when several are open -- a report between two identical-looking snapshots is worse than no report.
    try:
        lines.append('- **File**: %s' % os.path.basename(str(p.path)))
    except Exception:
        pass
    try:
        pi = p.get_project_info()
        for label, attr in [('Title', 'title'), ('Version', 'version'), ('Company', 'company'),
                            ('DefaultNamespace', 'default_namespace'), ('Author', 'author'),
                            ('Released', 'released')]:
            try:
                lines.append('- **%s**: %s' % (label, getattr(pi, attr)))
            except Exception:
                pass
    except Exception, e:
        lines.append('(( project info unavailable: %s ))' % e)
    return '\n'.join(lines) + '\n'


# ---------------------------------------------------------------------------------------------------
# Settings that are not code. Everything below reads the scripting object model by NAME, never via
# dir(): these objects are ExtendedObject[IScriptObject] proxies whose members are attached
# dynamically, so dir() shows only the .NET base members and reveals nothing about the real API.
# ---------------------------------------------------------------------------------------------------

def attr(o, n, default=''):
    """getattr that also survives a .NET property getter throwing.

    getattr(o, n, default) only swallows AttributeError, while these DeviceObject properties raise
    InvalidOperationException ('Operation not allowed on simple types') on the wrong parameter kind --
    which aborts the whole snapshot instead of skipping one value.
    """
    try:
        return getattr(o, n)
    except Exception:
        return default


def marker(o, n):
    try:
        return bool(getattr(o, n, False))
    except Exception:
        return False


def children(o):
    try:
        return list(o.get_children(False))
    except Exception:
        return []


UNIT_MS = {'ms': 1.0, 'us': 0.001, 's': 1000.0, 'm': 60000.0, 'h': 3600000.0}
# 'ms' before 'm' and 'us' before 's', or 't#100ms' parses as 100 minutes.
TIME_PART = re.compile(r'(?i)(\d+(?:\.\d+)?)\s*(ms|us|s|m|h)')
# THIS FILE MUST STAY PURE ASCII: it is execfile()'d by IronPython 2.7, which refuses any non-ASCII
# byte without a PEP 263 encoding line. So the micro sign is written as an escape and folded to 'u'
# before the units are looked up, instead of appearing literally as a dict key.
MICRO = u'\xb5'


def _text(v):
    """str() that survives a unicode value with a micro sign (str() would raise UnicodeEncodeError)."""
    try:
        s = v if isinstance(v, unicode) else str(v)
    except Exception:
        return u''
    return s.replace(MICRO, u'u')


def interval_ms(raw, unit):
    """Canonicalize a task interval to milliseconds.

    ME reports the interval either as the IEC literal ('t#100ms') or as a bare number whose unit sits
    in `interval_unit` ('25' + 'ms') -- both forms occur in one and the same task configuration. Diffing
    the raw strings would report a change of editor notation as a change of cycle time, and would miss
    that '25' and 't#25ms' are the same. Returns None if it cannot be parsed.
    """
    s = _text(raw).strip()
    if not s:
        return None
    parts = TIME_PART.findall(s)
    if parts and s.lower().startswith('t#'):
        return sum(float(v) * UNIT_MS[u.lower()] for v, u in parts)
    try:
        return float(s) * UNIT_MS.get(_text(unit).strip().lower(), 1.0)
    except ValueError:
        return None


def fmt_ms(ms):
    return ('%.6f' % ms).rstrip('0').rstrip('.') + ' ms'


def dump_tasks(p):
    """Task configuration per application: the cycle times, priorities and call order.

    Works from what the single tree walk in run() collected -- see _TASKS/_TASKCFGS.
    """
    cfgs, tasks = _TASKCFGS, _TASKS
    lines = ['# Task configuration', '']
    if not cfgs and not tasks:
        lines.append('_No task configuration in this project._')
        return '\n'.join(lines) + '\n'

    for cpath, _cfg in sorted(cfgs):
        lines.append('## %s' % cpath)
        lines.append('')
        mine = sorted([t for t in tasks if t[0].startswith(cpath + '/')])
        if not mine:
            lines.append('_(no tasks)_')
            lines.append('')
        for tpath, t in mine:
            lines.append('### %s' % tpath.rsplit('/', 1)[-1])
            lines.append('- Priority: %s' % attr(t, 'priority'))
            raw, unit = attr(t, 'interval'), attr(t, 'interval_unit')
            ms = interval_ms(raw, unit)
            if ms is None:
                lines.append('- Interval: (none)' if not str(raw).strip()
                             else '- Interval: %s [unit %s, not parsed]' % (raw, unit))
                if str(raw).strip():
                    _NOTES.append('unparsed interval on %s: %r (unit %r)' % (tpath, raw, unit))
            else:
                lines.append('- Interval: %s' % fmt_ms(ms))
            for label, name in (('Event', 'event'), ('External event', 'external_event')):
                v = attr(t, name)
                if str(v).strip():
                    lines.append('- %s: %s' % (label, v))
            wd = attr(t, 'watchdog', None)
            if wd is not None:
                if marker(wd, 'enabled'):
                    wms = interval_ms(attr(wd, 'time'), attr(wd, 'time_unit'))
                    lines.append('- Watchdog: enabled, time %s, sensitivity %s'
                                 % (fmt_ms(wms) if wms is not None else attr(wd, 'time'),
                                    attr(wd, 'sensitivity')))
                else:
                    lines.append('- Watchdog: disabled')
            # POU calls are CHILD OBJECTS of the task, and their order is the execution order -- so they
            # are numbered and NOT sorted (unlike everywhere else in this snapshot).
            calls = [obj_name(c) for c in children(t)]
            if calls:
                for i, c in enumerate(calls, 1):
                    lines.append('- Call %d: %s' % (i, c))
            else:
                lines.append('- Calls: (none)')
            lines.append('')
    return '\n'.join(lines) + '\n'


def dump_devices(p):
    """Device tree with identification, parameter values and I/O mapping.

    Parameters with no value, no default and no mapping are skipped: they are containers and online-only
    diagnostic entries, empty in an offline project. A value appearing later still shows as an added line.

    Works from what the single tree walk in run() collected -- see _DEVICES.
    """
    devs = _DEVICES
    lines = ['# Devices', '',
             '_Parameters without value, default and mapping are omitted (containers / online-only '
             'diagnostics)._', '']
    if not devs:
        lines.append('_No devices in this project._')
        return '\n'.join(lines) + '\n'

    total = 0
    for path, d in sorted(devs):
        lines.append('## %s' % path)
        ident = attr(d, 'get_device_identification', None)
        if callable(ident):
            try:
                di = ident()
                lines.append('- Identification: type=%s id=%s version=%s'
                             % (attr(di, 'type'), attr(di, 'id'), attr(di, 'version')))
            except Exception, e:
                _NOTES.append('device identification failed for %s: %s' % (path, e))
        try:
            params = list(d.get_all_parameters())
        except Exception, e:
            lines.append('- (( parameters unavailable: %s ))' % e)
            lines.append('')
            continue

        rows = []
        for prm in params:
            # _text() rather than str(): a parameter name, unit or value can carry a non-ASCII
            # character (degree sign, umlaut), and str() on that raises UnicodeEncodeError -- which
            # would abort the whole device dump over one label.
            pid = _text(attr(prm, 'Id'))
            nm = _text(attr(prm, 'VisibleName')) or _text(attr(prm, 'Description'))
            value = _text(attr(prm, 'Value'))
            default = _text(attr(prm, 'DefaultValue'))
            enum = _text(attr(prm, 'EnumerationValue'))
            maps = []
            iom = attr(prm, 'IoMapping', None)
            if iom is not None:
                addr = _text(attr(iom, 'IecAddress')).strip()
                try:
                    vms = list(attr(iom, 'VariableMappings', []) or [])
                except Exception:
                    vms = []
                for vm in vms:
                    var = _text(attr(vm, 'Variable')).strip()
                    if var:
                        maps.append('%s := %s' % (addr, var) if addr else var)
            if not value.strip() and not default.strip() and not maps:
                continue
            row = '- [%s] %s = %s' % (pid, nm, value)
            if enum.strip() and enum.strip() != value.strip():
                row += ' (%s)' % enum.strip()
            # Only a REAL default is worth showing. Channel parameters have none, and '(default )' on
            # thousands of channels is pure noise.
            if default.strip() and default.strip() != value.strip():
                row += ' (default %s)' % default
            for m in maps:
                row += ' -> %s' % m
            rows.append((str(pid), row))
        # Sorted on the parameter id, which is stable across versions; the order in which the device
        # description hands them out is not.
        for _k, row in sorted(rows, key=lambda r: (len(r[0]), r[0])):  # numeric-ish order on the id
            lines.append(row)
        total += len(rows)
        lines.append('')
    _NOTES.append('devices: %d, parameters dumped: %d' % (len(devs), total))
    return '\n'.join(lines) + '\n'


def run():
    global _PROJ
    ensure(OUT_DIR)
    p = globals().get('PROJ', None) or projects.primary
    _PROJ = p
    # Phase timings land in _notes.txt. A snapshot costs minutes on a machine project, so the only way
    # to know what is worth optimizing (and to notice a regression later) is to keep measuring it.
    t0 = time.time()
    tree = []
    for o in sorted(p.get_children(False), key=obj_name):
        dump_object(o, '', 0, tree)
    t_obj = time.time()
    w_obj = _WRITE_T[0]     # writes done so far are the per-object .st/.visu.xml files
    write(os.path.join(OUT_DIR, '_tree.txt'), '\n'.join(tree) + '\n')
    write(os.path.join(OUT_DIR, '_libraries.md'), dump_libraries(p))
    write(os.path.join(OUT_DIR, '_project.md'), dump_info(p))
    t_lib = time.time()
    write(os.path.join(OUT_DIR, '_tasks.md'), dump_tasks(p))
    t_task = time.time()
    write(os.path.join(OUT_DIR, '_devices.md'), dump_devices(p))
    t_dev = time.time()
    _NOTES.append('timing: objects %.1fs (visu export %.1fs, file writes %.1fs), libraries+info %.1fs, '
                  'tasks %.1fs, devices %.1fs, total %.1fs | %d objects, %d devices, %d tasks'
                  % (t_obj - t0, _VISU_T[0], w_obj, t_lib - t_obj, t_task - t_lib, t_dev - t_task,
                     t_dev - t0, len(tree), len(_DEVICES), len(_TASKS)))
    if _NOTES:
        write(os.path.join(OUT_DIR, '_notes.txt'), '\n'.join(_NOTES) + '\n')
    return len(tree)


_COUNT = run()
