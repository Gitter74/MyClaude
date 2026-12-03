import json,re,collections,sys
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'xform.py'),encoding='utf-8').read())   # builds calls, NAMES, NEWTR, TRID ...
EXPORT=CFG['export']
orig=json.load(open(EXPORT,encoding='utf-8'))
NODES={}
def walk(b,parent=None):
    full=(b.get('Path') or '')+';'+b['Name']
    assert full not in NODES,full
    NODES[full]=b
    for k in ('Actions','Methods','Properties'):
        for c in (b.get(k) or []): walk(c,full)
    for c in (b.get('Accessors') or []):
        if isinstance(c,dict): walk(c,full)
for b in orig: walk(b)
LOG=[]
edits=collections.defaultdict(list)   # full -> [(s,t,new)]
def rep(full,span,new,what):
    code=NODES[full]['Code']; s,t=span; raw=code[s:t]
    ls=len(raw)-len(raw.lstrip()); ts=len(raw)-len(raw.rstrip())
    s2,t2=s+ls,t-ts
    if code[s2:t2]!=new:
        edits[full].append((s2,t2,new))
        LOG.append(dict(pou=full,line=code[:s2].count('\n')+1,what=what,old=code[s2:t2],new=new))
for c in calls:
    nm=NAMES[(c['cat'],c['T'])]
    newenum='%s.%s'%(CATET[c['cat']],nm)
    rep(c['pou'],c['spans'][0],newenum,'errornr')
    if c['newtext']: rep(c['pou'],c['spans'][1],c['newtext'],'errortext')
    if c['newinfo']: rep(c['pou'],c['spans'][2],c['newinfo'],'info')
    if c['meth']!='dwCode' and len(c['args'])>5 and c['args'][5]!=CATSRC[c['cat']]:
        rep(c['pou'],c['spans'][5],CATSRC[c['cat']],'source')
# apply edits
changed={}
for full,lst in edits.items():
    code=NODES[full]['Code']
    lst=sorted(lst,key=lambda x:x[0],reverse=True)
    for i in range(len(lst)-1):
        assert lst[i+1][1]<=lst[i][0],('overlap',full)
    for s,t,new in lst: code=code[:s]+new+code[t:]
    changed[full]=code
# rename other references to old enum names
valid={cat_:set(n.upper() for k,n in NAMES.items() if k[0]==cat_) for cat_ in CATET}
oldmap=collections.defaultdict(set)
for c in calls:
    if c['args'][0].upper().startswith('ET_ERROR_'):
        oldmap[c['args'][0].upper()].add('%s.%s'%(CATET[c['cat']],NAMES[(c['cat'],c['T'])]))
ETCAT={'ET_ERROR_PRG':'PRG','ET_ERROR_COMMON':'COMMON','ET_ERROR_PORTAL':'PORTAL'}
SKIP=('ET_Error_PRG','ET_Error_COMMON','ET_Error_PORTAL','FC_GetErrorText_PRG','FC_GetErrorText_COMMON','FC_GetErrorText_PORTAL')
PROBLEMS=[]
for full,node in NODES.items():
    if full.split(';')[-1] in SKIP: continue
    code=changed.get(full,node.get('Code') or '')
    mk=mask(code)
    def sub(m):
        if mk[m.start():m.end()]!=m.group(0): return m.group(0)
        et=m.group(1).upper(); nm=m.group(2).upper()
        if nm in valid[ETCAT[et]]: return m.group(0)
        tgt=oldmap.get(et+'.'+nm)
        if tgt and len(tgt)==1:
            new=list(tgt)[0]
            LOG.append(dict(pou=full,line=code[:m.start()].count('\n')+1,what='rename-ref',old=m.group(0),new=new))
            return new
        PROBLEMS.append((full,code[:m.start()].count('\n')+1,m.group(0),sorted(tgt or [])))
        return m.group(0)
    new=re.sub(r'\b(ET_Error_(?:PRG|COMMON|PORTAL))\.(\w+)',sub,code,flags=re.I)
    if new!=code: changed[full]=new
    if node.get('Variables') and re.search(r'ET_Error_(PRG|COMMON|PORTAL)\.',node['Variables'],re.I):
        PROBLEMS.append((full,'vars','ET_Error ref in declaration',''))
# enums + text functions
def lit(T): return "'%s'"%T
ENUMPATH={'PRG':'Application;3_Functions;Errors;ET_Error_PRG','COMMON':None,'PORTAL':None}
for full in NODES:
    nm=full.split(';')[-1]
    if nm=='ET_Error_COMMON': ENUMPATH['COMMON']=full
    if nm=='ET_Error_PORTAL': ENUMPATH['PORTAL']=full
FCPATH={k:v.replace('ET_Error_','FC_GetErrorText_') for k,v in ENUMPATH.items()}
ENUMTXT={}
for cat_ in ('PRG','COMMON','PORTAL'):
    et=CATET[cat_]; fc='FC_GetErrorText_'+cat_
    items=[(n,k[1]) for k,n in NAMES.items() if k[0]==cat_]
    w=max(len(n) for n,_ in items)+1
    lines=['{attribute \'qualified_only\'}',"{attribute 'strict'}",'TYPE %s :'%et,'(']
    for i,(n,T) in enumerate(items):
        lines.append('\t%s:= %d%s'%(n.ljust(w),i+1,',' if i<len(items)-1 else ''))
    lines+=[');','END_TYPE','']
    ENUMTXT[cat_]=(ENUMPATH[cat_],'\n'.join(lines))
    fn=CATFN[cat_]
    body=['CASE i_dwErrorNumber OF']
    for n,T in items:
        tx=("%s(%d,'%s')"%(fn,TRID[fn][T],T)) if T in TRID[fn] else lit(T)+'(*NOTRANS*)'
        body.append('  %s.%s: %s := %s;'%(et,n.ljust(w),fc,tx))
    body+=['ELSE','  %s := \'\';'%fc,'END_CASE;','']
    vars_='FUNCTION %s : STRING(255)\nVAR_INPUT\n    i_dwErrorNumber : DWORD;\nEND_VAR\n'%fc
    ENUMTXT[cat_+'_FC']=(FCPATH[cat_],vars_,'\n'.join(body))
# writecode payload
out=[]
for full,code in changed.items():
    n=NODES[full]
    out.append({'Name':n['Name'],'Path':n['Path'],'Type':n['Type'],'Code':code})
for cat_ in ('PRG','COMMON','PORTAL'):
    p,v=ENUMTXT[cat_]; n=NODES[p]
    out.append({'Name':n['Name'],'Path':n['Path'],'Type':n['Type'],'Variables':v})
    p,v,c=ENUMTXT[cat_+'_FC']; n=NODES[p]
    out.append({'Name':n['Name'],'Path':n['Path'],'Type':n['Type'],'Variables':v,'Code':c})
json.dump(out,open('writecode.json','w',encoding='utf-8'),indent=1)
json.dump(LOG,open('log.json','w',encoding='utf-8'),indent=1)
print('blocks to write',len(out),'edits',len(LOG))
print('edit kinds',collections.Counter(l['what'] for l in LOG))
print('PROBLEMS',len(PROBLEMS))
for p in PROBLEMS: print('  ',p)
dup=collections.Counter((n['Name'],n['Path']) for n in out)
print('dup name/path',[k for k,v in dup.items() if v>1])
