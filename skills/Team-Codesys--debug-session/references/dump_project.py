# Read-only dump of every textual object of the project open in THIS ME instance
# (projects.primary): declaration + implementation, one file per object.
# Files are named by a hash of the object path (full paths exceed the Windows path
# limit in synced folders); the path is the first line of each file, and
# _index.txt maps hash -> path. Same format every time, so two dumps diff by path.
#
# Use: send this text through RunScript with OUT set to an empty folder in the
# debug folder's scratch\ (one folder per project and moment, e.g.
# scratch\<topic>\<PLC>_before\). Several PLCs: run it once per MCP instance.
import io, os, hashlib

OUT = r'<set: absolute path of an empty output folder>'

def path_of(o):
    parts = []
    while o is not None:
        try: parts.append(o.get_name())
        except: break
        try: o = o.parent
        except: break
    return list(reversed(parts))

def run(out):
    if not os.path.isdir(out): os.makedirs(out)
    idx = []
    def walk(o):
        for c in o.get_children():
            txt = u''
            try:
                if c.has_textual_declaration: txt += u'//== DECL ==\n' + c.textual_declaration.text + u'\n'
            except: pass
            try:
                if c.has_textual_implementation: txt += u'//== IMPL ==\n' + c.textual_implementation.text + u'\n'
            except: pass
            if txt:
                p = u';'.join(path_of(c)[1:])
                h = hashlib.md5(p.encode('utf-8')).hexdigest()[:12]
                f = io.open(os.path.join(out, h + u'.st'), 'w', encoding='utf-8', newline=u'\n')
                f.write(u'//PATH ' + p + u'\n' + txt.replace(u'\r\n', u'\n')); f.close()
                idx.append(h + u'\t' + p)
            walk(c)
    walk(projects.primary)
    f = io.open(os.path.join(out, u'_index.txt'), 'w', encoding='utf-8'); f.write(u'\n'.join(idx)); f.close()
    return len(idx)

_mcp_out = u'%d objects dumped to %s' % (run(OUT), OUT)
