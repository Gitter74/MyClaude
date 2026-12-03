import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
out=[]
def walk(b,parent=None):
    p=b.get('Path') or ''
    full=p+';'+b['Name']
    out.append({'full':full,'type':b.get('Type'),'vars':b.get('Variables') or '','code':b.get('Code') or '','excl':b.get('ExcludedFromBuild')})
    for k in ('Actions','Methods','Properties'):
        for c in (b.get(k) or []):
            walk(c,full)
        # properties may have accessors
    for c in (b.get('Accessors') or []):
        if isinstance(c,dict): walk(c,full)
for b in d: walk(b)
json.dump(out,open('flat.json','w',encoding='utf-8'),indent=0)
print(len(out))
