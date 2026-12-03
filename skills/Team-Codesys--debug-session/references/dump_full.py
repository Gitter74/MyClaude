# Full read-only fingerprint dump of the project open in THIS ME instance (IronPython, via MCP RunScript).
# Like the skill's dump_project.py (text objects, one .st per object, _index.txt), plus:
#  - every NON-textual object (SFC/ladder bodies, tasks, devices, symbol config, visus, folders...) is exported with
#    export_native (non-recursive) to NAT\<hash>.xml, with the volatile <Single Name="Timestamp"> lines removed;
#  - _objects.txt: hash \t kind(T/N) \t typeGuid \t objectGuid \t md5(content) \t path   for EVERY object.
# Two dumps diff by path (diff3.py, next to this file). Set OUT (debug folder) and NAT (local scratch: the XML is large).
import io, os, hashlib, re

OUT = globals().get('OUT_ARG', r'<set>')   # caller: OUT_ARG=...; NAT_ARG=...; execfile(r'<this file>')
NAT = globals().get('NAT_ARG', r'<set>')

def path_of(o):
    parts = []
    while o is not None:
        try: parts.append(o.get_name())
        except: break
        try: o = o.parent
        except: break
    return list(reversed(parts))

TS = re.compile(r'^\s*<Single Name="Timestamp" Type="long">\d+</Single>\s*$', re.M)

def run():
    for d in (OUT, NAT):
        if not os.path.isdir(d): os.makedirs(d)
    prj = projects.primary
    idx = []; objs = []; errs = []
    tmp = os.path.join(NAT, u'_tmp.xml')
    seen = set()
    def walk(o):
        for c in o.get_children():
            full = [unicode(x) for x in path_of(c)]
            # The path leaves out the top-level object (device, library manager, POU folder), as it always did, so dumps
            # stay comparable with older ones. A top-level object itself used to get an empty path, and all of them then
            # shared one file (hash d41d8cd98f00): it now gets '/' + its own name. A path that is already taken (two
            # controllers with the same children) gets the full path, top-level name included, and if needed its GUID.
            p = u';'.join(full[1:])
            if not p or p in seen: p = u'/' + u';'.join(full)
            if p in seen:
                try: p = p + u' {' + str(c.guid) + u'}'
                except: p = p + u' {?}'
            seen.add(p)
            h = hashlib.md5(p.encode('utf-8')).hexdigest()[:12]
            txt = u''
            try:
                if c.has_textual_declaration: txt += u'//== DECL ==\n' + c.textual_declaration.text + u'\n'
            except: pass
            try:
                if c.has_textual_implementation: txt += u'//== IMPL ==\n' + c.textual_implementation.text + u'\n'
            except: pass
            try: tg = str(c.type)
            except: tg = u'?'
            try: g = str(c.guid)
            except: g = u'?'
            impl_text = False
            try: impl_text = c.has_textual_implementation
            except: pass
            if txt:
                txt = txt.replace(u'\r\n', u'\n')
                f = io.open(os.path.join(OUT, h + u'.st'), 'w', encoding='utf-8', newline=u'\n')
                f.write(u'//PATH ' + p + u'\n' + txt); f.close()
                idx.append(h + u'\t' + p)
            kind = u'T'
            content = txt
            if not impl_text:
                # graphical body or non-code object: native export as well
                kind = u'N' if not txt else u'TN'
                try:
                    # an existing export file makes ME ask "overwrite?" for every object -> remove it first
                    if os.path.exists(tmp): os.remove(tmp)
                    prj.export_native([c], tmp, recursive=False)
                    f = io.open(tmp, 'r', encoding='utf-8'); x = f.read(); f.close()
                    x = TS.sub(u'', x)
                    f = io.open(os.path.join(NAT, h + u'.xml'), 'w', encoding='utf-8', newline=u'\n'); f.write(x); f.close()
                    content = txt + x
                except Exception as e:
                    errs.append(p + u' : ' + unicode(e)[:80])
                    content = txt + u'<export failed>'
            m = hashlib.md5(content.encode('utf-8')).hexdigest()
            objs.append(u'\t'.join([h, kind, tg, g, m, p]))
            walk(c)
    walk(prj)
    f = io.open(os.path.join(OUT, u'_index.txt'), 'w', encoding='utf-8'); f.write(u'\n'.join(idx)); f.close()
    f = io.open(os.path.join(OUT, u'_objects.txt'), 'w', encoding='utf-8'); f.write(u'\n'.join(objs)); f.close()
    f = io.open(os.path.join(OUT, u'_export_errors.txt'), 'w', encoding='utf-8'); f.write(u'\n'.join(errs)); f.close()
    return u'%d objects, %d text files, %d export errors -> %s' % (len(objs), len(idx), len(errs), OUT)

_mcp_out = run()
