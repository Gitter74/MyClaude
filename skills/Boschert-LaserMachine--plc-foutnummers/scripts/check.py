import json,re,collections,sys
# Controle foutnummers: python -I check.py <export.json>
exp=json.load(open(sys.argv[1],encoding='utf-8'))
FL=[]
def walk(b):
    FL.append(b)
    for k in ('Actions','Methods','Properties'):
        for c in (b.get(k) or []): walk(c)
for b in exp: walk(b)
import os
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'xform.py'),encoding='utf-8').read()
exec(src[src.index('def cat('):src.index('TR_RX=')])  # cat, mask, split_args
TR_RX=re.compile(r"\b(FC_Trans[CP]?)\s*\(\s*(\d+)\s*,\s*'((?:[^'$]|\$.)*)'\s*\)",re.I)
CATET={'PRG':'ET_ERROR_PRG','COMMON':'ET_ERROR_COMMON','PORTAL':'ET_ERROR_PORTAL'}
CATSRC={'PRG':'SOURCES._PROGRAM','COMMON':'SOURCES.COMMON','PORTAL':'SOURCE_PORTALLOADER'}
P=[]
enum={};fctext={}
for b in FL:
    full=(b.get('Path') or '')+';'+b['Name']
    if b['Name'] in ('ET_Error_PRG','ET_Error_COMMON','ET_Error_PORTAL'):
        vals=re.findall(r'^\s*(\w+)\s*:=\s*(\d+)',b['Variables'],re.M)
        enum[b['Name'].upper()]={n.upper():int(v) for n,v in vals}
        c=collections.Counter(int(v) for _,v in vals)
        if any(n>1 for n in c.values()): P.append(('dubbel nummer',b['Name']))
        if 0 in c: P.append(('waarde 0 in enum',b['Name']))
    if b['Name'].startswith('FC_GetErrorText_'):
        for m in re.finditer(r'(ET_Error_\w+)\.(\w+)\s*:\s*\w+\s*:=\s*(.*);',b['Code']):
            t=TR_RX.search(m.group(3)); t=t.group(3) if t else re.match(r"'((?:[^'$]|\$.)*)'",m.group(3)).group(1)
            fctext[(m.group(1).upper(),m.group(2).upper())]=t
used=collections.defaultdict(set)   # enum -> texts
for b in FL:
    full=(b.get('Path') or '')+';'+b['Name']; code=b.get('Code') or ''; mk=mask(code); c_=cat(full)
    for m in re.finditer(r'(?:\bfbError\.(SetError|ForwardError)|\b(SetSafetyMsg))\s*\(',mk):
        args,e=split_args(mk,m.end()-1); a=[code[s:t].strip() for s,t in args]
        ln=code[:m.start()].count('\n')+1
        if a[0] in ('i_dwErrorNumber','dwCode'): continue
        mm=re.fullmatch(r'(ET_Error_\w+)\.(\w+)',a[0],re.I)
        if not mm: P.append(('geen enum',full,ln,a[0])); continue
        et,nm=mm.group(1).upper(),mm.group(2).upper()
        if et!=CATET[c_]: P.append(('verkeerde enum voor map',full,ln,a[0]))
        if nm not in enum.get(et,{}): P.append(('onbekende enumwaarde',full,ln,a[0]))
        if a[1] in ("''",''): P.append(('geen fouttekst',full,ln))
        if len(a)>5 and a[5]!=CATSRC[c_]: P.append(('bron',full,ln,a[5]))
        t=TR_RX.search(a[1])
        if t: used[(et,nm)].add(t.group(3))
        else: used[(et,nm)].add(None)
    for m in re.finditer(r"dwCode\s*:=\s*(ET_Error_\w+)\.(\w+)\s*;\s*sText\s*:=\s*([^;]*);",code):
        t=TR_RX.search(m.group(3)); used[(m.group(1).upper(),m.group(2).upper())].add(t.group(3) if t else None)
for k,ts in used.items():
    ts2=set(t for t in ts if t is not None)
    if len(ts2)>1: P.append(('enum met meerdere teksten',k,ts2))
    if ts2 and k in fctext and fctext[k] not in ts2: P.append(('FC-tekst wijkt af',k,fctext[k],ts2))
for et,vals in enum.items():
    for nm in vals:
        if (et,nm) not in used: P.append(('ongebruikte enumwaarde',et,nm))
        if (et,nm) not in fctext: P.append(('geen tekst in FC_GetErrorText',et,nm))
for et in enum:
    c=collections.Counter(v.lower() for (e,n),v in fctext.items() if e==et)
    for t,n in c.items():
        if n>1: P.append(('dubbele tekst',et,t))
print('problemen:',len(P))
for p in P: print(' ',p)
