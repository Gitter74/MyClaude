"""Convert a Machine Expert diagnostics file (.pdi) to plain text.

Usage:  python -I pdi_to_text.py <file.pdi> <output folder>

A .pdi is a zip holding one XML (<pdinfo>). Writes to the output folder:
  controller_log.txt  the controller message logger (timestamps as the controller wrote them = its local time)
  safety_log.txt      the SLC safety logbook, sorted by header time (Unix seconds in the high 32 bits, local;
                      1970-01-01 = the SLC had no time base from the controller). SLC entries also carry timeDec
                      (ms since 1970, same local clock), still valid then. Module entries carry bootCount (did the module reboot?).
  summary.txt         sections present, entry counts, time ranges
Reads only; extracts nothing to disk except these text files.
"""
import sys, os, zipfile, datetime as dt
import xml.etree.ElementTree as ET


def text(node, path):
    n = node.find(path)
    return n.text.strip() if n is not None and n.text else ''


def main(pdi, out):
    os.makedirs(out, exist_ok=True)
    with zipfile.ZipFile(pdi) as z:
        xml_names = [n for n in z.namelist() if n.lower().endswith('.xml')]
        root = ET.fromstring(z.read(xml_names[0]))
    summary = ['source: %s (%s)' % (pdi, xml_names[0])]

    ctrl = root.find('data/controller')
    summary.append('controller sections: ' + ', '.join(c.tag for c in ctrl))

    ml = root.find('data/controller/messageloggers/messagelogger')
    if ml is not None:
        entries = list(ml.find('entries'))
        with open(os.path.join(out, 'controller_log.txt'), 'w', encoding='utf-8') as f:
            f.write('No | Timestamp | Type | Object | Instance | Code | Message1 | Message2\n')
            for e in entries:
                a = e.attrib
                f.write(' | '.join(a.get(k, '') for k in
                        ('No', 'Timestamp', 'Type', 'Object', 'Instance', 'Code', 'Message1', 'Message2')) + '\n')
        if entries:
            summary.append('controller log: %d lines, %s .. %s' % (
                len(entries), entries[0].get('Timestamp'), entries[-1].get('Timestamp')))

    sl = root.find('data/controller/SafetyLogbook')
    if sl is not None:
        rows = []
        for e in sl.findall('entry'):
            h, b = e.find('header'), e.find('body')
            v = int(text(h, 'timestamp/dec') or 0)
            t = dt.datetime(1970, 1, 1) + dt.timedelta(seconds=(v >> 32) + (v & 0xFFFFFFFF) / 2 ** 32)
            # SLC entries (format 2) also carry timeDec = ms since 1970 on the same (local) clock as the header, still valid when the header time is missing
            tdec = ''
            if b.get('format') == '2' and text(b, 'timeDec'):
                tdec = (dt.datetime(1970, 1, 1) + dt.timedelta(milliseconds=int(text(b, 'timeDec')))).strftime(
                    '%Y-%m-%d %H:%M:%S.%f')[:-3]
            rows.append((t, tdec, text(b, 'entryNumber'), text(b, 'bootCount'), text(h, 'station'), text(h, 'flags'), text(b, 'errorCode'),
                         text(b, 'errorInfo1'), text(b, 'errorInfo2'), b.get('format', '')))
        rows.sort(key=lambda r: (r[0], int(r[2] or 0)))
        with open(os.path.join(out, 'safety_log.txt'), 'w', encoding='utf-8') as f:
            f.write('HeaderTime(local) | timeDec(local) | entry | bootCount | station | flags | errorCode | info1 | info2'
                    ' | format\n')
            for r in rows:
                f.write('%s | %s\n' % (r[0].strftime('%Y-%m-%d %H:%M:%S.%f')[:-3], ' | '.join(r[1:])))
        dated = [r for r in rows if r[0].year > 1970]
        summary.append('safety logbook: %d entries, %d undated (1970), dated %s .. %s' % (
            len(rows), len(rows) - len(dated),
            dated[0][0] if dated else '-', dated[-1][0] if dated else '-'))

    with open(os.path.join(out, 'summary.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(summary) + '\n')
    print('\n'.join(summary))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
