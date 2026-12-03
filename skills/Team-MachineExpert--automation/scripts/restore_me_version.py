#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
restore_me_version.py - herstelt een Machine Expert-versie die de Schneider
Electric Software Installer uit zijn eigen inventaris heeft gegooid.

    python restore_me_version.py --list
    python restore_me_version.py --restore ESME-2.2.0.0-24.07.19.02 [--dry-run]

--list toont welke versies de installer kent en welke hij kwijt is. Een versie
geldt als "kwijt" als er nog installed-base-records voor bestaan
(InstalledBaseItemsTarget) maar er geen rij meer in Products staat.

--restore zet twee rijen terug: de Products-rij (gekloond van een gezonde versie
van hetzelfde product, IsInstalled = 1) en de ProductsBasicFiles-blob, die
opgebouwd wordt uit Schneiders eigen gepubliceerde bestanden.

Sluit de Software Installer voor je --restore draait. Er wordt altijd eerst een
backup van de database gemaakt.
"""

from __future__ import print_function

import argparse
import hashlib
import io
import os
import re
import shutil
import sqlite3
import sys
import xml.etree.ElementTree as ET
import zipfile

try:
    from urllib.request import urlopen
    from urllib.parse import quote
except ImportError:  # Python 2
    from urllib2 import urlopen
    from urllib import quote

DB_DEFAULT = r"C:\ProgramData\Schneider Electric\WebInstaller\Configuration.db"
BASE_URL = "https://www.seupdate.schneider-electric.com/download/SoMachine IIoT/Release"
BACKUP_SUFFIX = ".bak-before-restore"

# ESME-2.2.0.0-24.07.19.02  ->  ('ESME', '2.2.0.0', '24.07.19.02')
LABEL_RE = re.compile(r"^(?P<pid>[A-Za-z]+)-(?P<ver>\d+\.\d+\.\d+\.\d+)-(?P<build>[\d.]+)$")


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #

def parse_label(label):
    m = LABEL_RE.match(label)
    if not m:
        sys.exit("Onherkenbaar label: %r (verwacht bv. ESME-2.2.0.0-24.07.19.02)" % label)
    pid = m.group("pid")
    ver = [int(x) for x in m.group("ver").split(".")]
    build = [int(x) for x in m.group("build").split(".")]
    if len(build) != 4:
        sys.exit("Onherkenbaar buildnummer in label: %r" % label)
    return pid, ver, build, m.group("ver"), m.group("build")


def sha256_upper(data):
    return hashlib.sha256(data).hexdigest().upper().encode("ascii")


def fetch(url):
    print("  downloaden: %s" % url)
    safe = quote(url, safe=":/?&=%")
    resp = urlopen(safe, timeout=600)
    try:
        return resp.read()
    finally:
        resp.close()


def connect(db, writable):
    if not os.path.exists(db):
        sys.exit("Database niet gevonden: %s" % db)
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    if not writable:
        con.execute("PRAGMA query_only = ON")
    return con


# --------------------------------------------------------------------------- #
# --list
# --------------------------------------------------------------------------- #

def cmd_list(db):
    con = connect(db, writable=False)

    print("In de inventaris (tabel Products):")
    rows = con.execute(
        "SELECT p.Label, p.Name, p.IsInstalled, "
        "  (SELECT length(Content) FROM ProductsBasicFiles b "
        "    WHERE b.ProductLabel = p.Label) AS blob "
        "FROM Products p ORDER BY p.Name, p.Major, p.Minor").fetchall()
    for r in rows:
        print("  %-30s installed=%d  spec-blob=%s" % (
            r["Label"], r["IsInstalled"],
            ("%d bytes" % r["blob"]) if r["blob"] else "ONTBREEKT"))

    known = set(r["Label"] for r in rows)
    seen = [r[0] for r in con.execute(
        "SELECT DISTINCT ProductLabel FROM InstalledBaseItemsTarget ORDER BY 1")]
    missing = [s for s in seen if s not in known]

    print("\nOoit geregistreerd maar nu weg uit Products:")
    if missing:
        for s in missing:
            print("  %-30s  <-- herstelbaar" % s)
        print("\nHerstellen met:")
        for s in missing:
            print("  python restore_me_version.py --restore %s" % s)
    else:
        print("  (geen)")

    broken = [r["Label"] for r in rows if not r["blob"]]
    if broken:
        print("\nLet op - rij zonder spec-blob, die wist de installer bij de "
              "volgende start opnieuw:")
        for b in broken:
            print("  %s" % b)
    con.close()


# --------------------------------------------------------------------------- #
# --restore
# --------------------------------------------------------------------------- #

def build_blob(con, pid, ver_s, build_s, template_label):
    """Bouwt de ProductsBasicFiles-zip zoals de installer hem zelf opslaat."""
    tmpl = con.execute(
        "SELECT Content FROM ProductsBasicFiles WHERE ProductLabel = ?",
        (template_label,)).fetchone()
    if tmpl is None:
        sys.exit("Geen spec-blob gevonden bij de sjabloonversie %s" % template_label)
    tz = zipfile.ZipFile(io.BytesIO(tmpl[0]))

    sepl = tz.read("ProductList.sepl")
    sepl_ck = tz.read("ProductList.sepl.checksum")
    if sha256_upper(sepl) != sepl_ck:
        sys.exit("Checksumschema wijkt af - controleer dit script tegen de "
                 "installerversie voor je verdergaat.")
    tmpl_pvl = tz.read("%s/ProductVersionList.xml" % pid)

    # volledige catalogus ophalen en terugbrengen tot ons ene <Version>-element
    full = fetch("%s/%s/ProductVersionList.xml" % (BASE_URL, pid))
    pat = (r'[ \t]*<Version\b[^>]*id="%s"[^>]*buildNr="%s".*?</Version>\r?\n?'
           % (re.escape(ver_s), re.escape(build_s)))
    m = re.search(pat.encode("ascii"), full, re.S)
    if not m:
        sys.exit("Versie %s build %s staat niet in de catalogus van %s.\n"
                 "Controleer het label met --list." % (ver_s, build_s, pid))
    header = tmpl_pvl[:tmpl_pvl.index(b"<Version")]
    footer = tmpl_pvl[tmpl_pvl.rindex(b"</ProductVersionList>"):]
    pvl = header + m.group(0).lstrip(b" \t") + footer

    root = ET.fromstring(pvl.decode("utf-8-sig"))
    if len(list(root)) != 1:
        sys.exit("ProductVersionList bevat %d versies, verwacht 1" % len(list(root)))

    # de eigenlijke versiespecificatie (tientallen MB)
    vfolder = "V%d.%d" % tuple(int(x) for x in ver_s.split(".")[:2])
    spec_name = "%s_%s_%s.xml" % (pid, ver_s, build_s)
    spec = fetch("%s/%s/%s/%s" % (BASE_URL, pid, vfolder, spec_name))
    ET.fromstring(spec.decode("utf-8-sig"))  # moet welgevormde XML zijn
    print("  versiespecificatie: %d bytes, welgevormd" % len(spec))

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("ProductList.sepl", sepl)
        z.writestr("ProductList.sepl.checksum", sepl_ck)
        z.writestr("%s/ProductVersionList.xml" % pid, pvl)
        z.writestr("%s/ProductVersionList.xml.checksum" % pid, sha256_upper(pvl))
        z.writestr("%s/%s/%s" % (pid, vfolder, spec_name), spec)
    return buf.getvalue()


def cmd_restore(db, label, dry_run):
    pid, ver, build, ver_s, build_s = parse_label(label)

    con = connect(db, writable=False)
    if con.execute("SELECT 1 FROM Products WHERE Label = ?", (label,)).fetchone():
        print("%s staat al in Products - niets te doen." % label)
        con.close()
        return

    tmpl = con.execute(
        "SELECT * FROM Products WHERE Name = ? AND Label <> ? "
        "  AND Label IN (SELECT ProductLabel FROM ProductsBasicFiles) "
        "ORDER BY Major DESC, Minor DESC LIMIT 1", (pid, label)).fetchone()
    if tmpl is None:
        sys.exit("Geen gezonde %s-versie gevonden om als sjabloon te gebruiken." % pid)
    print("Sjabloonversie: %s" % tmpl["Label"])

    blob = build_blob(con, pid, ver_s, build_s, tmpl["Label"])
    print("  blob opgebouwd: %d bytes" % len(blob))

    row = dict(tmpl)
    row.update({
        "Label": label, "Name": pid,
        "Major": ver[0], "Minor": ver[1], "ServicePack": ver[2], "Patch": ver[3],
        "Year": build[0], "Month": build[1], "Day": build[2], "BuildOfDay": build[3],
        "InstalledLanguages": "en", "IsInstalled": 1,
    })
    con.close()

    if dry_run:
        print("\n--dry-run: database niet aangepast.")
        print("Zou invoegen: Products[%s] + ProductsBasicFiles[%s]" % (label, label))
        return

    backup = db + BACKUP_SUFFIX
    if not os.path.exists(backup):
        shutil.copy2(db, backup)
        print("Backup: %s" % backup)
    else:
        print("Backup bestaat al: %s" % backup)

    con = connect(db, writable=True)
    cols = list(row.keys())
    con.execute("DELETE FROM ProductsBasicFiles WHERE ProductLabel = ?", (label,))
    con.execute(
        "INSERT INTO Products (%s) VALUES (%s)"
        % (",".join("[%s]" % c for c in cols), ",".join("?" * len(cols))),
        [row[c] for c in cols])
    con.execute(
        "INSERT INTO ProductsBasicFiles (ProductLabel, Content) VALUES (?, ?)",
        (label, sqlite3.Binary(blob)))
    con.commit()
    con.close()

    print("\n%s hersteld. Start de Software Installer en controleer of de versie "
          "in de lijst staat." % label)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=DB_DEFAULT, help="pad naar Configuration.db")
    ap.add_argument("--list", action="store_true", help="toon inventaris en ontbrekende versies")
    ap.add_argument("--restore", metavar="LABEL", help="herstel deze versie")
    ap.add_argument("--dry-run", action="store_true", help="niets wegschrijven")
    args = ap.parse_args()

    if args.restore:
        cmd_restore(args.db, args.restore, args.dry_run)
    else:
        cmd_list(args.db)


if __name__ == "__main__":
    main()
