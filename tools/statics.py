"""Extend data/statics.tsv and rebuild its exclusion lists from scans of an installed game.

Usage: python tools/statics.py        (reads both scan archives from scans/, see tools/source.py)
Rows already in statics.tsv are never changed, moved or removed: their local IDs are in saves.
"""
import csv, re, struct
from collections import Counter
from source import BASES, DLC, MASTERS, ROOT, bounds, mesh, path, placements, text
from statics_rules import DONORS, FRAMES, RULES
from mesh import shapes

JUNK = 0x65BC
# A placement carrying any of these has a script, link, enable parent, pack-in, ship or workshop role.
ROLES = set('VMAD XLKR XESP XACT XATR XTEL XPRM XAPD XAPR XEMI XALP XWPK XLKT XPCK XPCS XALG XBPO XLRT XGDS XBSD BFCB'.split())
COLUMNS = 'BaseID Type EditorID Name Mass Body Kind Item Container Bounds Materials Keywords Mesh'.split()
PATTERNS = [(re.compile(p), n, w, k) for p, n, w, k in RULES]


def rule(editor):
    for pattern, name, mass, kind in PATTERNS:
        if pattern.fullmatch(editor):
            return name or ('Medical Kit' if editor[0] == 'M' else 'Chemistry Kit'), mass, kind


def fits(a):
    s = [a[i + 3] - a[i] for i in range(3)]
    return max(s) <= 2.05 and s[0] * s[1] * s[2] <= 1.2 and min(s) > .02


def weigh(a, kg):
    """Mass of the moving body. The game refuses to carry more than 100 while walking."""
    v = 1
    for i in range(3):
        v *= a[i + 3] - a[i]
    return round(min(45, max(1, 60 * v + 2 * kg)), 1)


def select():
    for form, (sig, flags, d) in sorted(BASES.items()):
        editor = text(d, b'EDID')
        r = rule(editor)
        if not r or flags & 0x20 or b'VMAD' in d or b'DEST' in d or b'ANAM' in d:
            continue
        b = mesh(path(d))
        a = bounds(b)
        bodies, materials = shapes(b)
        if not fits(a) or not bodies or not materials:
            continue
        free = all(x[0] == 2 and x[1] == 4 for x in bodies)
        if sig == 'MSTT' and free:                              # data/items.tsv has these
            continue
        keys = [k for k, in struct.iter_unpack('<I', d.get(b'KWDA', b'')) if k != JUNK]
        yield dict(BaseID='%08X' % form, Type=sig, EditorID=editor, Name=r[0], Mass='%g' % r[1],
                   Body='' if free else 'game' if path(d) in DONORS else 'frame' if path(d) in FRAMES else '%g' % weigh(a, r[1]), Kind=r[2],
                   Bounds=struct.pack('<6f', *a).hex(), Materials=d.get(b'MOLM', b'').hex(),
                   Keywords=','.join('%08X' % k for k in keys), Mesh=path(d))


def table():
    source = ROOT / 'data/statics.tsv'
    rows = list(csv.DictReader(source.read_text('ascii').splitlines(), delimiter='\t'))
    items = list(csv.DictReader((ROOT / 'data/items.tsv').read_text('ascii').splitlines(), delimiter='\t'))
    known = {r['BaseID'] for r in rows}
    used = [int(r['LocalID'], 16) for r in items] + [int(r[k], 16) for r in rows for k in ('Item', 'Container') if r[k]]
    free = max(used) + 1                                        # one number range for both tables
    for r in select():
        if r['BaseID'] in known:
            continue
        r['Item'], r['Container'], free = '%03X' % free, '', free + 1
        if r['Kind'] in ('box', 'cart'):
            r['Container'], free = '%03X' % free, free + 1
        rows.append(r)
    assert free <= 0x1000
    source.write_text('\n'.join(['\t'.join(COLUMNS)] + ['\t'.join(r[c] for c in COLUMNS) for r in rows]) + '\n', 'ascii')
    return rows, len(rows) - len(known)


def exclusions(rows):
    bases = {int(r['BaseID'], 16) for r in rows}
    home, skip, dlc = {}, set(), {}
    for plugin, refs in placements():
        own = len(MASTERS[plugin])
        for ref, base, flags, tags in refs:
            linked = tags & ROLES or flags & 0x400
            if plugin == 'Starfield.esm':
                if base in bases:
                    home[ref] = base
                    if linked:
                        skip.add(ref)
            elif ref >> 24 == 0:                                # changes a base-game placement
                if ref in home and (linked or flags & 0x820 or base != home[ref]):
                    skip.add(ref)
            elif plugin in DLC and ref >> 24 in (own, 0xFD) and (base >> 24 or base in bases) and linked:
                dlc.setdefault(plugin, set()).add(ref & (0xFFFF if ref >> 24 == 0xFD else 0xFFFFFF))
    return home, skip, dlc


def main():
    rows, new = table()
    home, skip, dlc = exclusions(rows)
    (ROOT / 'data/exclusions-statics.txt').write_text(''.join('%08X\n' % i for i in sorted(skip)), 'ascii')
    out = []
    for plugin in DLC:
        out += ['#\t' + plugin] + ['%06X' % i for i in sorted(dlc.get(plugin, ()))]
    (ROOT / 'data/exclusions-statics-dlc.txt').write_text('\n'.join(out) + '\n', 'ascii')
    print('%d kinds (%d new)' % (len(rows), new), dict(Counter(r['Kind'] for r in rows)))
    print('%d placements in Starfield.esm, %d excluded' % (len(home), len(skip)), {p: len(v) for p, v in dlc.items()})


if __name__ == '__main__':
    main()
