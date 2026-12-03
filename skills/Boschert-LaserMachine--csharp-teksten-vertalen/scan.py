"""Scanner volgens de regels van AUT_TranslationHelper_C (zie skill Boschert-LaserMachine--csharp-teksten-vertalen).
Leest enkel; schrijft inventory_<repo>.json in de map van waaruit het gestart wordt (draai het vanuit de scratchpad, niet vanuit de skillmap).
Gebruik: python -I scan.py [LM] [FC]"""
import json, os, re, subprocess, sys, html
import xml.etree.ElementTree as ET

REPOS = {
    'LM': dict(root=r'R:\Projects\Boschert\BOSHERT_LaserMachine', ns='BoschertCNC.Resources.Languages'),
    'FC': dict(root=r'R:\Projects\Boschert\BOSCHERT_Common', ns='Boschert_Functions.Resources.Languages'),
}
PROPS = ['Text', 'TextLabel', 'TextUnit', 'Title', 'Text_Information']
CTX_SEARCH = [("PROGRAM.LOG.ADD", 3), ("PROGRAM.LOG.ADD(STRING.FORMAT", 3), ("PROGRAM.NEWFORMNAME =", 3),
              ("SHOWFORM(", 3), ("TOSTRING(", 2), ("LOGGER?.ADD(", 2), (".NAME = ", 2), (".FILTER = ", 2),
              (".WRITELINE", 5), ("FIND", 5), ("REPLACE", 5), ("CONTAINS", 5), ("TAG ==", 5)]
LIT = re.compile(r'"(?:\\.|[^"\\])*"')


def read(path):
    b = open(path, 'rb').read()
    if b.startswith(b'\xef\xbb\xbf'):
        return b[3:].decode('utf-8'), 'utf-8-sig'
    try:
        return b.decode('utf-8'), 'utf-8'
    except UnicodeDecodeError:
        return b.decode('cp1252'), 'cp1252'


def load_filters(root):
    t = ET.parse(os.path.join(root, 'Translation.xml')).getroot()
    tf = [e.text or '' for e in t.findall('./Filters/string')]
    lf = [e.text or '' for e in t.findall('./LineFilters/string')]
    return tf, lf


def load_resx(path):
    t = ET.parse(path).getroot()
    d = {}
    for e in t.findall('data'):
        if e.get('type') or e.get('mimetype'):
            continue
        v = e.find('value')
        d[e.get('name')] = v.text if v is not None and v.text is not None else ''
    return d


def check_context(text, context):
    c = context.strip().upper(); t = text.upper()
    for s in ('//', '[', 'DEBUG.PRINT', 'PROGRAM.LOG.ADD'):
        if c.startswith(s):
            return False
    pos = c.find(t)
    if pos > 0:
        sub = c[:pos]
        for s, n in CTX_SEARCH:
            p = c.rfind(s)
            if 0 <= p < pos and p > len(sub) - len(s) - n:
                return False
        if 'ADJUSTCONTROLPROPERTY(' in c:
            return False
    return True


def is_filter(text, line, tf):
    if text == '' or text.startswith('\\') or text.startswith('.'):
        return 'empty/escape/dot'
    if not re.search(r'[a-zA-Z]{2}', text):
        return 'no 2 letters'
    if 'AUTOMOTION' in text.upper():
        return 'automotion'
    for f in tf:
        if f.upper() == text.strip().upper():
            return 'textfilter'
    if not check_context(text, line):
        return 'context'
    return None


def unescape(s):
    # C# regular literal -> echte tekst
    out = []; i = 0
    while i < len(s):
        ch = s[i]
        if ch == '\\' and i + 1 < len(s):
            n = s[i + 1]; m = {'n': '\n', 't': '\t', 'r': '\r', '"': '"', "'": "'", '\\': '\\', '0': '\0'}
            out.append(m.get(n, '\\' + n)); i += 2
        else:
            out.append(ch); i += 1
    return ''.join(out)


def doubt(text, line, start):
    """Eigen oordeel (skill 2.6). Geeft reden of None."""
    pre = line[:start]
    code_pre = re.sub(r'"(?:\\.|[^"\\])*"', '""', pre)
    if '//' in code_pre or '/*' in code_pre:
        return 'in commentaar'
    s = text.strip()
    if re.search(r'(==|!=)\s*$', code_pre) or re.match(r'^\s*(==|!=)', line[start + len(text) + 2:]):
        return 'vergelijking'
    if re.search(r'(Equals|StartsWith|EndsWith|Split|IndexOf|Contains|Replace|Trim|TrimEnd|TrimStart|Substring|Parse|TryParse|Regex\.\w+|Match)\s*\(\s*[^()]*$', code_pre):
        return 'parse/vergelijk-argument'
    if re.search(r'\bcase\s*$', code_pre):
        return 'case-label'
    if re.search(r'\[\s*$', code_pre):
        return 'indexsleutel'
    if re.search(r'(Path\.|File\.|Directory\.|Registry|Xml|Json|Attribute|GetValue|SetValue|Tag\b|\.Tag\s*=|Columns|Cells|DataPropertyName|Process\.Start|Resources\.|GetString\(|Font\(|FontFamily|Color\.)', code_pre):
        return 'bestand/registry/xml/tag/kolom/resource'
    if re.search(r'[\\/]', s) and ' ' not in s:
        return 'pad'
    if re.search(r'\.[A-Za-z0-9]{2,4}$', s) and ' ' not in s:
        return 'bestandsextensie'
    if re.search(r'^\*?\.\w+', s):
        return 'bestandsextensie'
    if ' ' not in s and ('_' in s or re.search(r'[a-z][A-Z]', s) or re.search(r'^[A-Z0-9]{2,}\d', s)):
        return 'identifier-achtig'
    if re.search(r'^[GM]\d', s) or re.search(r'\bG\d{1,3}\b', s) and ' ' not in s:
        return 'G-code'
    if re.search(r'^\{\d+(:[^}]*)?\}$', s) or re.fullmatch(r'[#0.,%:;\-+ ]+', s):
        return 'formaat'
    if re.search(r'(Plc|PLC|Comm|Somm|SOMM)\w*\.', code_pre) and not re.search(r'(MessageBox|Show|Text\s*=|Error|Warning)', code_pre):
        return 'naar PLC?'
    return None


def make_key(text, used_upper):
    b = text.strip('"').encode('ascii', 'replace')
    n = min(len(b), 50)
    arr = bytearray(b[:n])
    for i in range(n):
        c = arr[i]
        if not (97 <= c <= 122 or 65 <= c <= 90 or 48 <= c <= 57):
            arr[i] = 95
    name = arr.decode('ascii')
    if re.match(r'^\d[^<]+', name):
        name = '_' + name
    name = name.lower()
    name = name[0].upper() + name[1:] if len(name) > 1 else name.upper()
    new = name; nr = 0
    while new.upper() in used_upper:
        nr += 1; new = name + str(nr)
    return new


def scope_files(root):
    os.chdir(root)
    h = subprocess.check_output(['git', 'log', '-1', '--format=%h', '--', 'Resources/Languages/UIStrings.resx'], text=True).strip()
    files = set(subprocess.check_output(['git', 'diff', '--name-only', h, '--', '*.cs'], text=True).split())
    files |= set(subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard', '--', '*.cs'], text=True).split())
    out = set()
    for f in files:
        if not os.path.exists(f):
            continue
        low = f.lower()
        if re.search(r'(^|/)(obj|bin)/', low) or 'resources/languages/uistrings' in low or os.path.basename(f).startswith('SOMM_') or 'chcnetsdk' in low:
            continue
        out.add(f)
        # pair .cs <-> .Designer.cs
        if f.endswith('.Designer.cs'):
            p = f[:-12] + '.cs'
        else:
            p = f[:-3] + '.Designer.cs'
        if os.path.exists(p):
            out.add(p)
    return h, sorted(out)


def marker_state():
    return dict(ns=False, trans=None, notrans='_-_-_-_-_-')


def update_marker(st, line):
    if 'namespace ' in line:
        st['ns'] = True
    elif '//TRANSREGION' in line:
        pass
    elif '//TRANSMARK=' in line:
        sp = line.split('=')
        st['trans'] = sp[1] if len(sp) == 2 else None; st['notrans'] = None
    elif '//NOTRANSMARK=' in line:
        sp = line.split('=')
        st['notrans'] = sp[1] if len(sp) == 2 else None; st['trans'] = None


def skip_by_marker(st, line):
    if not st['ns']:
        return False
    if st['trans'] is not None and st['trans'] not in line:
        return True
    if st['notrans'] is not None and st['notrans'] in line:
        return True
    return False


def scan_cs(path, tf, lf):
    txt, enc = read(path)
    lines = txt.split('\n')
    st = marker_state(); items = []; interp = []
    in_tc = False; depth = 0
    for i, raw in enumerate(lines):
        line = raw.rstrip('\r')
        update_marker(st, line)
        if skip_by_marker(st, line):
            continue
        if any(f in line for f in lf):
            continue
        for m in LIT.finditer(line):
            lit = m.group(0)[1:-1]
            prefix = line[max(0, m.start() - 2):m.start()]
            kind = 'interp' if prefix.endswith('$') or prefix == '$@' or prefix == '@$' else ('verbatim' if prefix.endswith('@') else 'plain')
            f = is_filter(lit, line, tf)
            if f:
                continue
            d = doubt(lit, line, m.start())
            rec = dict(file=path, line=i + 1, raw=lit, text=unescape(lit) if kind != 'verbatim' else lit.replace('""', '"'), kind=kind, doubt=d, ctx=line.strip()[:220])
            # concatenation?
            after = line[m.end():].lstrip(); before = line[:m.start()].rstrip()
            if after.startswith('+') or before.endswith('+'):
                rec['concat'] = True
            items.append(rec)
    return items, enc


def scan_designer(path, tf, lf):
    """Designerteksten in InitializeComponent(). Meerregelige waarden ("a" + <regel> "b";) worden samengevoegd."""
    txt, enc = read(path)
    lines = txt.split('\n')
    st = marker_state(); res = []
    found = False; opened = 0; closed = 0; accessed = False
    for i, raw in enumerate(lines):
        line = raw.rstrip('\r')
        update_marker(st, line)
        if skip_by_marker(st, line):
            continue
        if ' InitializeComponent()' in line:
            found = True
        if not found:
            continue
        opened += line.count('{')
        if opened > 0:
            accessed = True
        closed += line.count('}')
        if accessed and opened == closed:
            break
        if any(f in line for f in lf):
            continue
        for prop in PROPS:
            m = re.match(r'\s*(this|)\.(.*)\.' + prop + r'(\s*=)\s(.*)', line)
            if not m:
                continue
            val = m.group(4).strip(); j = i
            while val.endswith('+') and j + 1 < len(lines):
                j += 1; val = val + ' ' + lines[j].strip()
            lit_re = r'"(?:\\.|[^"\\])*"'
            if not re.fullmatch('(' + lit_re + r')(\s*\+\s*' + lit_re + ')*;', val):
                break
            lit = ''.join(p[1:-1] for p in re.findall(lit_re, val))
            text = unescape(lit)
            if is_filter(lit, line, tf):
                break
            lhs = line.split('=')[0].strip()
            res.append(dict(file=path, line=i + 1, lhs=lhs, prop=prop, raw=lit, text=text))
            break
    return res


def current_tc(path):
    txt, enc = read(path)
    m = re.search(r'void TranslateComponent\(\)\s*\{(.*?)\n\s*\}', txt, re.S)
    if not m:
        return None
    body = m.group(1)
    return [l.strip() for l in body.split('\n') if l.strip()]


OUTDIR = os.getcwd()


def main(key):
    cfg = REPOS[key]; root = cfg['root']
    tf, lf = load_filters(root)
    resx = load_resx(os.path.join(root, r'Resources\Languages\UIStrings.resx'))
    zu = load_resx(os.path.join(root, r'Resources\Languages\UIStrings.zu.resx'))
    by_text = {}
    for k, v in resx.items():
        by_text.setdefault(v, k)
    used_upper = {k.upper() for k in resx}
    h, files = scope_files(root)
    out = dict(repo=key, root=root, last_round=h, files=files, code=[], designer={}, newkeys={}, zu_only=sorted(set(zu) - set(resx)), base_only=sorted(set(resx) - set(zu)))

    def key_for(text, raw):
        if text in by_text:
            return by_text[text], False
        if text in out['newkeys'].values():
            return [k for k, v in out['newkeys'].items() if v == text][0], True
        k = make_key(raw, used_upper); used_upper.add(k.upper()); out['newkeys'][k] = text
        return k, True

    for f in files:
        if f.endswith('.Designer.cs'):
            continue
        items, enc = scan_cs(f, tf, lf)
        for it in items:
            it['enc'] = enc
            if it['doubt'] is None and it['kind'] != 'interp':
                it['key'], it['new'] = key_for(it['text'], it['raw'])
            out['code'].append(it)
        des = f[:-3] + '.Designer.cs'
        src = des if os.path.exists(des) else f
        d = scan_designer(src, tf, lf)
        if not d:
            continue
        tc = current_tc(f)
        curkeys = {}
        for l in (tc or []):
            mm = re.match(r'(.*?)\s*=\s*\S*UIStrings\.(\w+);', l)
            if mm: curkeys[re.sub(r'\s+', '', mm.group(1))] = mm.group(2)
        def loose(a): return re.sub(r'[^ -~]', '?', a or '')
        exp = []
        for it in d:
            ck = curkeys.get(re.sub(r'\s+', '', it['lhs']))
            if ck in resx and loose(resx[ck]) == loose(it['text']):
                k, new = ck, False
            else:
                k, new = key_for(it['text'], it['raw'])
            exp.append(f"{it['lhs']} = {cfg['ns']}.UIStrings.{k};")
            it['key'] = k; it['new'] = new
        cur = [l for l in (tc or []) if 'base.TranslateComponent' not in l]
        expn = [re.sub(r'\s+', ' ', l) for l in exp]
        curn = [re.sub(r'\s+', ' ', l) for l in cur]
        out['designer'][f] = dict(items=d, has_tc=tc is not None, same=(expn == curn), missing=[l for l in expn if l not in curn], extra=[l for l in curn if l not in expn])
    json.dump(out, open(os.path.join(OUTDIR, f'inventory_{key}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    c = out['code']
    print(key, 'files', len(files), '| code literals', len(c), 'plain-ok', sum(1 for x in c if x['doubt'] is None and x['kind'] != 'interp'),
          'interp', sum(1 for x in c if x['kind'] == 'interp'), 'doubt', sum(1 for x in c if x['doubt']),
          '| designer files', len(out['designer']), 'TC differs', sum(1 for v in out['designer'].values() if not v['same']),
          '| new keys', len(out['newkeys']), '| zu_only', len(out['zu_only']), 'base_only', len(out['base_only']))


if __name__ == '__main__':
    for k in sys.argv[1:] or REPOS:
        main(k)
