"""Vertaalronde Boschert PLC-project.

Gebruik:
  python vertaalronde.py analyse <export.json>                      -> rapport op stdout
  python vertaalronde.py apply   <export.json> <outdir> [wrap.json] -> writecode.json, *.plc.txt, log-fragmenten
  python vertaalronde.py check   <export.json> <langdir>            -> controle code <-> bestanden

<export.json> = resultaat van CodesysServer GetCode('*') (alle blokken).
wrap.json     = lijst [{"path":..,"section":..,"line":..,"text":..}] van goedgekeurde nieuwe literals om in te wikkelen.
"""
import json, re, sys, os, collections

FUNCS = {'': 'FC_Trans', 'C': 'FC_TransC', 'P': 'FC_TransP'}
FILES = {'': 'Fiber.plc.txt', 'C': 'Common.plc.txt', 'P': 'Loader.plc.txt'}


def walk(b, parent=None):
    yield b
    for k in ('Methods', 'Actions', 'Properties'):
        for c in (b.get(k) or []):
            yield from walk(c, b)


def full_path(x):
    return x['Path'] + ';' + x['Name']


def area(path):
    """Map op het hoogste niveau van de POU-pool: <pool>;BOS_Common;... of <pool>;PortalLoader;..."""
    parts = path.split(';')
    if parts[0] == 'Application' or len(parts) < 2:
        return ''
    return {'BOS_Common': 'C', 'PortalLoader': 'P'}.get(parts[1], '')


# ---------------------------------------------------------------- tokenizer
def scan(src):
    """Geeft lijst (kind, start, end) met kind in comment/string; rest is code."""
    out = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if src.startswith('//', i):
            j = src.find('\n', i)
            j = n if j < 0 else j
            out.append(('comment', i, j)); i = j
        elif src.startswith('(*', i):
            depth, j = 1, i + 2
            while j < n and depth:
                if src.startswith('(*', j): depth += 1; j += 2
                elif src.startswith('*)', j): depth -= 1; j += 2
                else: j += 1
            out.append(('comment', i, j)); i = j
        elif c in "'\"":
            j = i + 1
            while j < n:
                if src[j] == '$': j += 2; continue
                if src[j] == c: j += 1; break
                j += 1
            out.append(('string', i, j)); i = j
        else:
            i += 1
    return out


class Section:
    def __init__(self, blk, sec, src):
        self.blk, self.sec, self.src = blk, sec, src
        self.path = full_path(blk)
        self.tokens = scan(src)
        self.cmask = bytearray(len(src))   # 1 = in commentaar, 2 = in string
        for k, s, e in self.tokens:
            v = 1 if k == 'comment' else 2
            for p in range(s, min(e, len(src))):
                self.cmask[p] = v

    def line(self, pos):
        return self.src.count('\n', 0, pos) + 1

    def code_at(self, pos):
        return pos < len(self.cmask) and self.cmask[pos] == 0

    def match_paren(self, open_pos):
        depth, j = 0, open_pos
        while j < len(self.src):
            if self.cmask[j] == 0:
                ch = self.src[j]
                if ch == '(': depth += 1
                elif ch == ')':
                    depth -= 1
                    if depth == 0: return j
            j += 1
        return -1

    def split_args(self, s, e):
        """Splits argumenten tussen s (na '(') en e (positie ')') op top-level komma's."""
        args, depth, start = [], 0, s
        for j in range(s, e):
            if self.cmask[j]: continue
            ch = self.src[j]
            if ch in '([': depth += 1
            elif ch in ')]': depth -= 1
            elif ch == ',' and depth == 0:
                args.append((start, j)); start = j + 1
        args.append((start, e))
        return args


def strip_ws(sec, s, e):
    while s < e and sec.src[s].isspace(): s += 1
    while e > s and sec.src[e - 1].isspace(): e -= 1
    return s, e


def is_single_literal(sec, s, e):
    s, e = strip_ws(sec, s, e)
    for k, ts, te in sec.tokens:
        if k == 'string' and ts == s and te == e and sec.src[s] == "'":
            return True
    return False


DIAG = ['AddToList', 'AddToList2', 'AddToDiag', 'AddToDiagList', 'AddToDiagList2', 'AddToDiagnostics']
MERGE_NAME = re.compile(r'(MergeStrings\d+|\.Merge\d+)$', re.I)


def enclosing_merge(sec, pos):
    """Positie van '(' van de dichtstbijzijnde omsluitende Merge-aanroep, of None."""
    depth, j = 0, pos
    while j > 0:
        j -= 1
        if sec.cmask[j]: continue
        ch = sec.src[j]
        if ch == ')': depth += 1
        elif ch == '(':
            if depth == 0:
                m = re.search(r'([A-Za-z_][\w\.]*)\s*$', sec.src[:j])
                if m and MERGE_NAME.search(m.group(1)):
                    return j, m.start(1)
                if not m: return None
                pos = j; 
                return enclosing_merge(sec, j)
            depth -= 1
        elif ch == ';' and depth == 0:
            return None
    return None


FC_RE = re.compile(r'\bFC_TRANS([CP]?)\s*\(', re.I)


def find_calls(sec):
    calls = []
    for m in FC_RE.finditer(sec.src):
        if not sec.code_at(m.start()):
            continue
        op = m.end() - 1
        cl = sec.match_paren(op)
        if cl < 0: continue
        args = sec.split_args(op + 1, cl)
        if len(args) != 2:
            calls.append(dict(kind='bad', fn=m.group(1).upper(), s=m.start(), e=cl + 1, sec=sec)); continue
        (a1s, a1e), (a2s, a2e) = args
        a1s, a1e = strip_ws(sec, a1s, a1e)
        num = sec.src[a1s:a1e]
        lit = is_single_literal(sec, a2s, a2e)
        a2s, a2e = strip_ws(sec, a2s, a2e)
        calls.append(dict(kind='lit' if (lit and num.isdigit()) else 'expr', fn=m.group(1).upper(),
                          s=m.start(), e=cl + 1, name_e=m.start() + len('FC_Trans' + m.group(1)),
                          num_s=a1s, num_e=a1e, num=num, arg_s=a2s, arg_e=a2e,
                          text=sec.src[a2s + 1:a2e - 1] if lit else sec.src[a2s:a2e], sec=sec))
    return calls


def load_sections(export):
    d = json.load(open(export, encoding='utf-8'))
    secs = []
    for b in d:
        for x in walk(b):
            for sec in ('Variables', 'Code'):
                src = x.get(sec)
                if src:
                    secs.append(Section(x, sec, src))
    return d, secs


# -------------------------------------------------------- nieuwe literals
NOTRANS_LINE = re.compile(r'//\s*NOTRANS\b', re.I)
TARGET_RE = re.compile(r'\b(q_sStatus|q_sError|sStatus|sError|q_sMessage|sMessage|q_sWarning|sWarning)\s*:=\s*$', re.I)


def block_notranspou(blk):
    return any('(*NOTRANSPOU*)' in (blk.get(k) or '').upper().replace(' ', '') for k in ('Variables', 'Code'))


def notrans_regions(sec):
    src = sec.src
    if block_notranspou(sec.blk):
        return [(0, len(src))]
    regs = []
    for m in re.finditer(r'\(\*\s*NOTRANSBLOCK\s*\*\)', src, re.I):
        e = re.search(r'\(\*\s*/\s*NOTRANSBLOCK\s*\*\)', src[m.end():], re.I)
        regs.append((m.start(), m.end() + (e.end() if e else len(src))))
    return regs


def in_regions(pos, regs):
    return any(s <= pos < e for s, e in regs)


def literal_excluded(sec, ts, te, regs):
    text = sec.src[ts + 1:te - 1]
    if in_regions(ts, regs): return 'NOTRANSPOU/BLOCK'
    after = sec.src[te:te + 40]
    if re.match(r'\s*\(\*\s*NOTRANS\s*\*\)', after, re.I): return '(*NOTRANS*)'
    ls = sec.src.rfind('\n', 0, ts) + 1
    le = sec.src.find('\n', te); le = len(sec.src) if le < 0 else le
    if NOTRANS_LINE.search(sec.src[ls:le]): return '//NOTRANS'
    if not re.search(r'[A-Za-z]{3,}', re.sub(r'\{\d+\}', '', text)): return 'geen woorden'
    return None


def enclosing_call(sec, pos, names):
    """Naam van de dichtstbijzijnde omsluitende functie-aanroep uit names (of None)."""
    depth, j = 0, pos
    while j > 0:
        j -= 1
        if sec.cmask[j]: continue
        ch = sec.src[j]
        if ch == ')': depth += 1
        elif ch == '(':
            if depth == 0:
                m = re.search(r'([A-Za-z_][\w\.]*)\s*$', sec.src[:j])
                nm = m.group(1) if m else ''
                for n in names:
                    if nm.upper().endswith(n.upper()): return nm, j
                return enclosing_call(sec, j, names) if nm else None
            depth -= 1
        elif ch == ';' and depth == 0:
            return None
    return None


def find_new_literals(sec, call_spans):
    """Kandidaten: string-literals die naar de HMI gaan en niet in een FC_Trans staan."""
    regs = notrans_regions(sec)
    cands = []
    for k, ts, te in sec.tokens:
        if k != 'string' or sec.src[ts] != "'": continue
        if any(s <= ts < e for s, e in call_spans): continue
        if sec.sec == 'Variables': continue
        why = literal_excluded(sec, ts, te, regs)
        if why: continue
        if enclosing_call(sec, ts, DIAG + ['FC_FileExist', 'FC_ExistsDir', 'FC_CreateDir']):
            continue
        if enclosing_merge(sec, ts):
            continue
        before = sec.src[:ts]
        ctx = None
        if TARGET_RE.search(before): ctx = 'toewijzing'
        else:
            enc = enclosing_call(sec, ts, ['SetError', 'Show', 'FC_MakeText_EXT1', 'FC_MakeText_EXT2', 'FC_MakeText_EXT3', 'FC_MakeText_EXT4', 'FC_MakeText_EXT5', 'FC_MakeText_EXT6', 'FC_MakeText_EXT7', 'FC_MakeText_EXT8', 'FC_MakeText1', 'FC_MakeText2', 'FC_MakeText3', 'FC_MakeText4'])
            if enc:
                nm, op = enc
                cl = sec.match_paren(op)
                args = sec.split_args(op + 1, cl)
                idx = next((i for i, (a, b) in enumerate(args) if a <= ts < b), -1)
                if nm.upper().endswith('SETERROR') and idx == 1: ctx = 'SetError-tekst'
                elif nm.upper().endswith('SHOW'): ctx = 'MessageBox.Show'
                elif 'MAKETEXT' in nm.upper() and idx == 0:
                    # resultaat moet zelf naar een bestemming gaan
                    if TARGET_RE.search(sec.src[:op - len(nm)]): ctx = 'MakeText->toewijzing'
                    else:
                        enc2 = enclosing_call(sec, op - len(nm), ['SetError', 'Show'])
                        if enc2: ctx = 'MakeText->' + enc2[0]
        if ctx:
            cands.append(dict(path=sec.path, section=sec.sec, line=sec.line(ts), text=sec.src[ts + 1:te - 1], ctx=ctx, s=ts, e=te))
    return cands


# ----------------------------------------------------------------- analyse
def analyse(export):
    d, secs = load_sections(export)
    rep = collections.defaultdict(list)
    allcalls = []
    for sec in secs:
        calls = find_calls(sec)
        allcalls += calls
        spans = [(c['s'], c['e']) for c in calls]
        rep['new'] += find_new_literals(sec, spans)
    for c in allcalls:
        c['path'] = c['sec'].path; c['line'] = c['sec'].line(c['s']); c['area'] = area(c['path'])
    return d, secs, allcalls, rep


def cmd_analyse(export):
    d, secs, calls, rep = analyse(export)
    print('calls', len(calls), collections.Counter((c['fn'], c['area'], c['kind']) for c in calls))
    print('\n== FC_Trans met niet-literal / bad')
    for c in calls:
        if c['kind'] != 'lit':
            print(c['path'], c['sec'].sec, c['line'], c['sec'].src[c['s']:c['e']][:160].replace('\n', ' '))
    print('\n== FC_Trans in NOTRANS-gebied')
    for sec in secs:
        regs = notrans_regions(sec)
        for c in calls:
            if c['sec'] is sec and in_regions(c['s'], regs):
                print(c['path'], sec.sec, c['line'], c['text'][:80])
    print('\n== verkeerde functie voor map')
    for c in calls:
        if c['fn'] != c['area']:
            print(c['path'], c['line'], FUNCS[c['fn']], '->', FUNCS[c['area']], c['text'][:60])
    print('\n== kandidaten nieuwe literals:', len(rep['new']))
    for n in rep['new']:
        print(f"{n['ctx']:22} {n['path']} [{n['section']}:{n['line']}] '{n['text']}'")



# ------------------------------------------------------------------- apply
SKIP_BLOCKS = ('Translations;FC_TransC', 'Translations;FC_TransP')


def enclosing_diag(sec, pos):
    return enclosing_call(sec, pos, DIAG) is not None


def merge_in_destination(sec, op, name_s):
    """Staat de Merge-aanroep (naam start op name_s) op een HMI-bestemming?"""
    if TARGET_RE.search(sec.src[:name_s]):
        return 'toewijzing'
    enc = enclosing_call(sec, name_s, ['SetError', 'Show'])
    if enc:
        nm, op2 = enc
        cl = sec.match_paren(op2)
        args = sec.split_args(op2 + 1, cl)
        idx = next((i for i, (a, b) in enumerate(args) if a <= name_s < b), -1)
        if nm.upper().endswith('SETERROR') and idx == 1: return 'SetError-tekst'
        if nm.upper().endswith('SHOW') and idx in (1, 2): return 'MessageBox.Show'
    return None


def plan_section(sec, report):
    """Lijst edits: dict(s, e, kind, area, text|None, build=callable(id)->str)."""
    edits = []
    if any(sec.path.endswith(b) for b in SKIP_BLOCKS):
        return edits
    a = area(sec.path)
    fn = FUNCS[a]
    regs = notrans_regions(sec)
    calls = find_calls(sec)
    merge_spans = []
    # C. Merge-omzetting op HMI-bestemmingen
    if sec.sec == 'Code' and not block_notranspou(sec.blk):
        for m in re.finditer(r'\b([A-Za-z_][\w\.]*?)(MergeStrings\d+|\.Merge\d+)\s*\(', sec.src):
            ns = m.start(1)
            if not sec.code_at(ns) or in_regions(ns, regs): continue
            if any(s <= ns < e for s, e in merge_spans): continue
            op = m.end() - 1
            dest = merge_in_destination(sec, op, ns)
            if not dest: continue
            cl = sec.match_paren(op)
            args = sec.split_args(op + 1, cl)
            tmpl, vars_, ok = '', [], True
            for (x, y) in args:
                x, y = strip_ws(sec, x, y)
                if is_single_literal(sec, x, y):
                    lit = sec.src[x + 1:y - 1]
                    if '{' in lit or '}' in lit: ok = False
                    tmpl += lit
                else:
                    vars_.append(sec.src[x:y]); tmpl += '{%d}' % len(vars_)
            if not re.search(r'[A-Za-z]{3,}', re.sub(r'\{\d+\}', '', tmpl)):
                continue
            if not ok or len(vars_) > 8:
                report['merge_niet_omgezet'].append((sec.path, sec.sec, sec.line(ns), sec.src[ns:cl + 1]))
                continue

            def build(i, fn=fn, tmpl=tmpl, vars_=vars_):
                t = "%s(%d,'%s')" % (fn, i, tmpl)
                return t if not vars_ else 'FC_MakeText_EXT%d(%s,%s)' % (len(vars_), t, ','.join(vars_))
            edits.append(dict(s=ns, e=cl + 1, kind='merge->FC_MakeText_EXT', area=a, text=tmpl, build=build))
            merge_spans.append((ns, cl + 1))
    # A. bestaande aanroepen
    handled = []
    for c in calls:
        if any(s <= c['s'] < e for s, e in merge_spans): continue
        if any(s <= c['s'] < e for s, e in handled): continue
        if c['kind'] == 'expr':
            src = sec.src[c['arg_s']:c['arg_e']]
            inner = [ic for ic in calls if c['arg_s'] <= ic['s'] < c['arg_e'] and ic['kind'] == 'lit']
            if inner and inner[0]['s'] == c['arg_s'] and inner[0]['e'] == c['arg_e']:
                ic = inner[0]

                def build(i, ic=ic, sec=sec):
                    return sec.src[ic['s']:ic['num_s']] + str(i) + sec.src[ic['num_e']:ic['e']]
                edits.append(dict(s=c['s'], e=c['e'], kind='dubbele FC_Trans samengevoegd', area=a, text=ic['text'], build=build))
                handled.append((c['s'], c['e']))
                report['conflict'].append((sec.path, sec.sec, sec.line(c['s']), 'dubbele vertaalaanroep samengevoegd', sec.src[c['s']:c['e']]))
            elif re.fullmatch(r"'(?:\$.|[^'])*'\s*\(\*\s*NOTRANS\s*\*\)", src.strip(), re.I):
                edits.append(dict(s=c['s'], e=c['e'], kind='NOTRANS-tekst uit FC_Trans gehaald', area=a, text=None,
                                  build=lambda i, src=src: src.strip()))
                handled.append((c['s'], c['e']))
                report['conflict'].append((sec.path, sec.sec, sec.line(c['s']), 'FC_Trans rond NOTRANS-tekst verwijderd', sec.src[c['s']:c['e']]))
            else:
                report['conflict'].append((sec.path, sec.sec, sec.line(c['s']), 'FC_Trans met niet-literal tekst, niet aangepast', sec.src[c['s']:c['e']]))
            continue
        if c['kind'] != 'lit': continue
        if enclosing_diag(sec, c['s']):
            lit = sec.src[c['arg_s']:c['arg_e']]
            edits.append(dict(s=c['s'], e=c['e'], kind='diagnose: vertaling verwijderd', area=a, text=None, build=lambda i, lit=lit: lit))
            continue
        if in_regions(c['s'], regs):
            report['conflict'].append((sec.path, sec.sec, sec.line(c['s']), 'FC_Trans in NOTRANS-gebied (wel hernummerd)', sec.src[c['s']:c['e']]))
        name = sec.src[c['s']:c['name_e']]
        newname = name if c['fn'] == a else fn

        def build(i, c=c, sec=sec, newname=newname):
            return newname + sec.src[c['name_e']:c['num_s']] + str(i) + sec.src[c['num_e']:c['e']]
        kind = 'hernummerd' if c['fn'] == a else 'functie aangepast + hernummerd'
        edits.append(dict(s=c['s'], e=c['e'], kind=kind, area=a, text=c['text'], build=build))
    # B. nieuwe literals
    spans = [(c['s'], c['e']) for c in calls] + merge_spans
    for n in find_new_literals(sec, spans):
        text = n['text']

        def build(i, fn=fn, text=text):
            return "%s(%d,'%s')" % (fn, i, text)
        edits.append(dict(s=n['s'], e=n['e'], kind='nieuwe tekst (' + n['ctx'] + ')', area=a, text=text, build=build))
    edits.sort(key=lambda x: x['s'])
    for x, y in zip(edits, edits[1:]):
        if y['s'] < x['e']:
            raise Exception('overlap in %s: %r / %r' % (sec.path, sec.src[x['s']:x['e']], sec.src[y['s']:y['e']]))
    return edits


def line_groups(sec, edits):
    groups = []
    for ed in edits:
        ls, le = sec.line(ed['s']), sec.line(max(ed['s'], ed['e'] - 1))
        if groups and ls <= groups[-1][1]:
            groups[-1][1] = max(groups[-1][1], le); groups[-1][2].append(ed)
        else:
            groups.append([ls, le, [ed]])
    return groups


def cmd_apply(export, outdir):
    d, secs = load_sections(export)
    report = collections.defaultdict(list)
    plans = [(sec, plan_section(sec, report)) for sec in secs]
    ids = {'': {}, 'C': {}, 'P': {}}
    for sec, eds in plans:
        for ed in eds:
            if ed['text'] is not None and ed['text'] not in ids[ed['area']]:
                ids[ed['area']][ed['text']] = len(ids[ed['area']]) + 1
    changed_blocks = {}
    log_code = []
    stats = collections.Counter()
    for sec, eds in plans:
        if not eds: continue
        src = sec.src
        lines = src.split('\n')
        offs = [0]
        for L in lines: offs.append(offs[-1] + len(L) + 1)

        def gid(ed):
            return ids[ed['area']].get(ed['text']) if ed['text'] is not None else None
        for ls, le, ged in line_groups(sec, eds):
            a, b = offs[ls - 1], offs[le] - 1
            orig = src[a:b]
            new, pos = '', a
            for ed in ged:
                new += src[pos:ed['s']] + ed['build'](gid(ed)); pos = ed['e']
                stats[ed['kind']] += 1
            new += src[pos:b]
            if new != orig:
                log_code.append((sec.path, sec.sec, ls if ls == le else '%d-%d' % (ls, le), orig, new,
                                 '; '.join(sorted(set(e['kind'] for e in ged)))))
        out, pos = '', 0
        for ed in eds:
            out += src[pos:ed['s']] + ed['build'](gid(ed)); pos = ed['e']
        out += src[pos:]
        if out != src:
            blk = sec.blk
            entry = changed_blocks.setdefault(id(blk), {'Name': blk['Name'], 'Path': blk['Path'], 'Type': blk.get('Type')})
            entry[sec.sec] = out
    os.makedirs(outdir, exist_ok=True)
    json.dump(list(changed_blocks.values()), open(os.path.join(outdir, 'writecode.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    bad_enc = []
    for a, fname in FILES.items():
        rows = sorted((i, t) for t, i in ids[a].items())
        with open(os.path.join(outdir, fname), 'w', encoding='cp1252', errors='replace', newline='') as f:
            for i, t in rows:
                try: t.encode('cp1252')
                except UnicodeEncodeError: bad_enc.append((fname, i, t))
                f.write('%d;%s\r\n' % (i, t))
    report['teken_buiten_cp1252'] = bad_enc
    report['lange_tekst'] = [(FILES[a], i, t) for a in ids for t, i in ids[a].items() if len(t) > 200]
    json.dump(dict(code=log_code, report={k: v for k, v in report.items()}, stats=stats,
                   max={FILES[a]: len(ids[a]) for a in ids}),
              open(os.path.join(outdir, 'log.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('gewijzigde blokken', len(changed_blocks), 'gewijzigde lijnen(groepen)', len(log_code))
    print('stats', dict(stats))
    print('aantal teksten', {FILES[a]: len(ids[a]) for a in ids})
    for k, v in report.items(): print(k, len(v))


def cmd_check(export, langdir):
    d, secs = load_sections(export)
    files = {}
    for a, fn in FILES.items():
        files[a] = {}
        for L in open(os.path.join(langdir, fn), encoding='cp1252').read().splitlines():
            n, t = L.split(';', 1); files[a][int(n)] = t
    problems = 0
    seen = {a: {} for a in FILES}
    for sec in secs:
        if any(sec.path.endswith(b) for b in SKIP_BLOCKS): continue
        calls = find_calls(sec)
        for c in calls:
            if c['kind'] != 'lit': continue
            a = area(sec.path)
            msg = None
            if c['fn'] != a: msg = 'functie past niet bij map'
            elif int(c['num']) == 0: msg = 'nummer 0'
            elif files[a].get(int(c['num'])) != c['text']: msg = 'tekst wijkt af van bestand'
            elif seen[a].setdefault(int(c['num']), c['text']) != c['text']: msg = 'nummer met 2 teksten'
            elif enclosing_diag(sec, c['s']): msg = 'FC_Trans in diagnose'
            if msg:
                problems += 1; print(msg, sec.path, sec.line(c['s']), c['text'][:60])
        for n in find_new_literals(sec, [(c['s'], c['e']) for c in calls]):
            problems += 1; print('onvertaalde literal', n['path'], n['line'], n['text'][:60])
    for a in FILES:
        unused = set(files[a]) - set(seen[a])
        if unused: problems += 1; print('ongebruikt in', FILES[a], sorted(unused)[:20])
    print('problemen:', problems)


if __name__ == '__main__':
    if sys.argv[1] == 'analyse':
        cmd_analyse(sys.argv[2])
    elif sys.argv[1] == 'apply':
        cmd_apply(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'check':
        cmd_check(sys.argv[2], sys.argv[3])
