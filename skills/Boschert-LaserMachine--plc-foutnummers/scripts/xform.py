import json,re,collections,sys
CFG=json.load(open('config.json',encoding='utf-8'))
FLAT=json.load(open('flat.json',encoding='utf-8'))
BLK={b['full']:b for b in FLAT}
CATFN={'PRG':'FC_Trans','COMMON':'FC_TransC','PORTAL':'FC_TransP'}
CATSRC={'PRG':'SOURCES._PROGRAM','COMMON':'SOURCES.COMMON','PORTAL':'SOURCE_PORTALLOADER'}
CATET={'PRG':'ET_Error_PRG','COMMON':'ET_Error_COMMON','PORTAL':'ET_Error_PORTAL'}
def cat(full):
    if ';BOS_Common;' in full: return 'COMMON'
    if ';BOS_PortalLoader;' in full: return 'PORTAL'
    return 'PRG'
def mask(s):
    out=list(s);i=0;n=len(s)
    while i<n:
        c=s[i]
        if c=="'":
            j=i+1
            while j<n:
                if s[j]=='$': j+=2; continue
                if s[j]=="'": break
                j+=1
            i=j+1
        elif s.startswith('//',i):
            j=s.find('\n',i); j=n if j<0 else j
            for k in range(i,j): out[k]=' '
            i=j
        elif s.startswith('(*',i):
            d=1;j=i+2
            while j<n and d>0:
                if s.startswith('(*',j): d+=1;j+=2
                elif s.startswith('*)',j): d-=1;j+=2
                else: j+=1
            for k in range(i,min(j,n)):
                if s[k]!='\n': out[k]=' '
            i=j
        else: i+=1
    return ''.join(out)
def split_args(s,i):
    d=0;args=[];st=i+1;j=i+1
    while j<len(s):
        c=s[j]
        if c=="'":
            k=j+1
            while k<len(s):
                if s[k]=='$': k+=2; continue
                if s[k]=="'": break
                k+=1
            j=k+1; continue
        if c in '([': d+=1
        elif c in ')]':
            if d==0: args.append((st,j)); return args,j
            d-=1
        elif c==',' and d==0: args.append((st,j)); st=j+1
        j+=1
    raise Exception('unterminated')
TR_RX=re.compile(r"\b(FC_Trans[CP]?)\s*\(\s*(\d+)\s*,\s*'((?:[^'$]|\$.)*)'\s*\)",re.I)
def normfn(f): return {'fc_trans':'FC_Trans','fc_transc':'FC_TransC','fc_transp':'FC_TransP'}[f.lower()]
TRID={'FC_Trans':{},'FC_TransC':{},'FC_TransP':{}}
MAXID={'FC_Trans':0,'FC_TransC':0,'FC_TransP':0}
for b in FLAT:
    for src in ('code','vars'):
        for m in TR_RX.finditer(b[src]):
            fn=normfn(m.group(1)); i=int(m.group(2))
            if i>0: TRID[fn].setdefault(m.group(3),i); MAXID[fn]=max(MAXID[fn],i)
LANG=CFG['taalmap'].replace(chr(92),'/').rstrip('/')+'/'
FILEOF={'FC_Trans':'Fiber.plc.txt','FC_TransC':'Common.plc.txt','FC_TransP':'Loader.plc.txt'}
for fn,fnm in FILEOF.items():
    for l in open(LANG+fnm,encoding='cp1252'):
        if ';' in l:
            i,t=l.rstrip('\r\n').split(';',1)
            MAXID[fn]=max(MAXID[fn],int(i))
NEWTR=[]
def trcall(c,T):
    fn=CATFN[c]
    if T in TRID[fn]: i=TRID[fn][T]
    else:
        MAXID[fn]+=1; i=MAXID[fn]; TRID[fn][T]=i; NEWTR.append((fn,i,T))
    return "%s(%d,'%s')"%(fn,i,T)
OLDTXT={}
for full,b in BLK.items():
    nm=full.split(';')[-1]
    if nm in ('FC_GetErrorText_PRG','FC_GetErrorText_COMMON'):
        for m in re.finditer(r"(ET_Error_\w+)\.(\w+)\s*:\s*FC_GetErrorText_\w+\s*:=\s*'((?:[^'$]|\$.)*)'",b['code']):
            OLDTXT[m.group(1).upper()+'.'+m.group(2).upper()]=m.group(3)
OLDENUM={}
for full,b in BLK.items():
    nm=full.split(';')[-1]
    if nm in ('ET_Error_PRG','ET_Error_COMMON','ET_Error_PORTAL'):
        OLDENUM[nm.upper()]=[m.group(1) for m in re.finditer(r'^\s*(\w+)\s*:=\s*\d+',b['vars'],re.M)]
SPELL={n.upper():n for v in OLDENUM.values() for n in v}
calls=[]
for b in FLAT:
    code=b['code']; mk=mask(code)
    for m in re.finditer(r'(?:\bfbError\.(SetError|ForwardError)|\b(SetSafetyMsg))\s*\(',mk):
        meth=m.group(1) or m.group(2)
        args,e=split_args(mk,m.end()-1)
        a=[code[s:t].strip() for s,t in args]
        if a[0] in ('i_dwErrorNumber','dwCode'): continue
        calls.append(dict(pou=b['full'],cat=cat(b['full']),meth=meth,args=a,spans=args,start=m.start(),line=code[:m.start()].count('\n')+1,excl=b['excl']))
    for m in re.finditer(r"dwCode\s*:=\s*(ET_Error_\w+\.\w+)\s*;\s*sText\s*:=\s*([^;]*?)\s*;",code):
        calls.append(dict(pou=b['full'],cat=cat(b['full']),meth='dwCode',args=[m.group(1),m.group(2)],spans=[(m.start(1),m.end(1)),(m.start(2),m.end(2))],start=m.start(),line=code[:m.start()].count('\n')+1,excl=b['excl']))
def lookback(code,pos,var):
    best=None
    for m in re.finditer(r'(?<![\w.])'+re.escape(var)+r'\s*:=',code[:pos]):
        best=m
    if not best: return None
    if code[:pos].count('\n')-code[:best.start()].count('\n')>12: return None
    e=code.find(';',best.end())
    return code[best.end():e]
# manual overrides: (pou-suffix, line) -> dict(T=..., text=expr|None, info=expr|None)
MAN=json.load(open('manual.json',encoding='utf-8'))
UNRES=[]
for c in calls:
    a=c['args']; code=BLK[c['pou']]['code']
    c['newtext']=None; c['newinfo']=None
    key='%s|%d'%(c['pou'].split(';')[-1],c['line'])
    if key in MAN:
        o=MAN[key]; c['T']=o['T']
        if o.get('text')=='TR': c['newtext']=trcall(c['cat'],o['T'])
        elif o.get('text'): c['newtext']=o['text'].replace('TR()',trcall(c['cat'],o['T']))
        if o.get('info'): c['newinfo']=o['info']
        continue
    t=a[1]
    m=TR_RX.search(t)
    if m: c['T']=m.group(3); continue
    if re.fullmatch(r"'((?:[^'$]|\$.)*)'\s*(\(\*NOTRANS\*\))?",t):
        lit=re.match(r"'((?:[^'$]|\$.)*)'",t).group(1)
        if lit!='':
            c['T']=lit
            if c['meth']=='dwCode': c['newtext']=trcall(c['cat'],lit)
            continue
    if len(a)>2 and a[2].startswith('fbDiag.'):
        c['T']='Diagnostics error'; c['newtext']=trcall(c['cat'],'Diagnostics error'); continue
    if t=="''":
        e=a[0].upper()
        if e in OLDTXT:
            T=OLDTXT[e]; c['T']=T; c['newtext']=trcall(c['cat'],T); continue
        info=a[2]
        rules=[('PRG_PositionStamp','Error positioning stamp'),('PRG_OpenCloseStamp','Open/Close stamp error'),
               ('PRG_PositionStripper','Error positioning stripper'),('PRG_ToolChange','Toolchange error'),('G_fbLaser','Laser error')]
        done=False
        for k,T in rules:
            if info.startswith(k): c['T']=T; c['newtext']=trcall(c['cat'],T); done=True; break
        if done: continue
        mm=re.match(r'STAT\[(.+)\]\.stErrorInfo',info)
        if mm:
            c['T']='{1}-error'; c['newtext']="FC_MakeText_EXT1(%s,CONFIG[%s].stInit.sAxisName)"%(trcall(c['cat'],'{1}-error'),mm.group(1)); continue
    if re.fullmatch(r'\w+',t):
        ex=lookback(code,c['start'],t)
        if ex:
            m=TR_RX.search(ex)
            if m: c['T']=m.group(3); continue
            mm=re.fullmatch(r"\s*'((?:[^'$]|\$.)*)'\s*(\(\*NOTRANS\*\))?\s*",ex)
            if mm: c['T']=mm.group(1); continue
    c['T']=None; UNRES.append(c)
print('calls',len(calls),'unresolved',len(UNRES))
for c in UNRES: print('  UNRES','%s|%d'%(c['pou'].split(';')[-1],c['line']),c['meth'],c['args'][:3])
if UNRES: sys.exit(1)
# ---------- normalise texts
NORM=json.load(open('textnorm.json',encoding='utf-8'))
for c in calls:
    k='%s|%s'%(c['cat'],c['T'])
    if k in NORM: c['Tnew']=NORM[k]
# case/space-insensitive merge per cat: canonical = most used variant
grp=collections.defaultdict(collections.Counter)
for c in calls:
    T=c.get('Tnew',c['T'])
    grp[(c['cat'],T.strip().lower())][T.strip()]+=1
for c in calls:
    T=c.get('Tnew',c['T'])
    canon=grp[(c['cat'],T.strip().lower())].most_common(1)[0][0]
    if canon!=c['T']:
        if c['newtext'] is None:
            old=c['T']
            r=re.sub(TR_RX,lambda m: trcall(c['cat'],canon) if m.group(3)==old else m.group(0),c['args'][1],count=1)
            if r==c['args'][1]:
                print('WARN cannot rewrite text',c['pou'],c['line'],old,'->',canon)
            if r!=c['args'][1]: c['newtext']=r
        else:
            c['newtext']=c['newtext'].replace("'"+c['T']+"'","'"+canon+"'")
            # fix id for canonical
            c['newtext']=re.sub(TR_RX,lambda m: trcall(c['cat'],canon) if m.group(3)==canon else m.group(0),c['newtext'])
        c['T']=canon
# ---------- enum names
def genname(T):
    s=re.sub(r'\{\d\}','',T).replace("$'",'')
    s=re.sub(r'[^A-Za-z0-9]+','_',s).strip('_')
    if len(s)>45:
        s=s[:45]; s=s[:s.rfind('_')] if '_' in s[20:] else s
    if not re.match(r'[A-Za-z]',s): s='E_'+s
    return s
def textkey(t): return re.sub(r'[^a-z0-9]','',t.lower())
keys=collections.OrderedDict()
for c in calls:
    k=(c['cat'],c['T'])
    keys.setdefault(k,[]).append(c)
NAMES={}
NAMEOVR=json.load(open('nameovr.json',encoding='utf-8'))
JUNK={'FWD_0','FWD_57','UNKNOWN'}
for cat_ in ('PRG','COMMON','PORTAL'):
    ks=[k for k in keys if k[0]==cat_]
    oldof={}; users=collections.defaultdict(set)
    for k in ks:
        olds=set(c['args'][0].split('.')[-1].upper() for c in keys[k] if c['args'][0].upper().startswith('ET_ERROR_'))
        nonold=any(not c['args'][0].upper().startswith('ET_ERROR_') for c in keys[k])
        oldof[k]=olds if (len(olds)==1 and not nonold) else set()
        for o in olds: users[o].add(k)
    used=set()
    for k in ks:
        nm=NAMEOVR.get(k[1])
        if nm is None and oldof[k]:
            o=list(oldof[k])[0]; g=genname(k[1])
            if len(users[o])==1 and o not in JUNK and not (g.upper().startswith(o) and len(g)>len(o)) and not k[1]=='Diagnostics error':
                nm=SPELL.get(o,o)
        if nm is None: nm=genname(k[1])
        base=nm;i=2
        while nm.upper() in used: nm='%s_%d'%(base,i); i+=1
        used.add(nm.upper()); NAMES[k]=nm
json.dump({'calls':calls,'names':{'%s|%s'%k:v for k,v in NAMES.items()},'newtr':NEWTR},open('plan.json','w',encoding='utf-8'),indent=1)
with open('plan.txt','w',encoding='utf-8') as o:
    for cat_ in ('PRG','COMMON','PORTAL'):
        o.write('==== %s\n'%cat_)
        for k,v in NAMES.items():
            if k[0]!=cat_: continue
            olds=sorted(set(c['args'][0] for c in keys[k]))
            o.write('%-45s %-60s %3d  <- %s\n'%(v,"'"+k[1]+"'",len(keys[k]),', '.join(olds)))
    o.write('==== new translations\n')
    for t in NEWTR: o.write('%s %d %s\n'%t)
print('enum entries', collections.Counter(k[0] for k in NAMES))
print('new translations',len(NEWTR))
