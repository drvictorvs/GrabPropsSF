"""Read-only scan of Starfield's static objects for Grab Props SF.

Copies the records, meshes and placements of static props (set dressing, items, furniture).
Writes ONE file next to this script: GrabPropsSF-meshes.zip. Nothing in the game or mod folders is changed.

Usage: python scan_meshes.py <game folder> [MO2 base folder]
"""
import collections, json, mmap, struct, sys, time, zipfile, zlib
from pathlib import Path

if len(sys.argv) not in (2, 3):
    sys.exit(__doc__)
GAME = Path(sys.argv[1])
MO2 = Path(sys.argv[2]) if len(sys.argv) > 2 else GAME    # no profile there: only the game's own plugins
OUT = Path(__file__).resolve().parent / 'GrabPropsSF-meshes.zip'
DATA = GAME / 'Data'
HEAD = struct.Struct('<4sIII').unpack_from
SUB = struct.Struct('<4sH').unpack_from
U32 = struct.Struct('<I').unpack_from
LODGE = 0x0006BB29
POOL = ('setdressing\\', 'items\\', 'furniture\\')
KINDS = b'STAT SCOL MSTT MISC ACTI FURN CONT DOOR LIGH PKIN TERM FLOR BOOK ALCH AMMO WEAP ARMO KEYM NOTE GBFM'.split()
PLACED = (b'CELL', b'WRLD')                   # groups holding placed references
START = time.time()


def say(text):
    print('[%4ds] %s' % (time.time() - START, text), flush=True)


def body(m, i, size, flags):
    raw = m[i + 24:i + 24 + size]
    return zlib.decompress(raw[4:]) if flags & 0x40000 else raw


def fields(raw):
    i, end, big = 0, len(raw), None
    while i + 6 <= end:
        key, n = SUB(raw, i)
        i += 6
        if big is not None:
            n, big = big, None
        if key == b'XXXX':
            big = U32(raw, i)[0]
        else:
            yield key, raw[i:i + n]
        i += n


def top_groups(m):
    i, end = 24 + U32(m, 4)[0], len(m)
    while i + 24 <= end:
        sig, size, label, _ = HEAD(m, i)
        if sig != b'GRUP' or size < 24:
            raise ValueError('unexpected data at %X' % i)
        yield m[i + 8:i + 12], i, i + size
        i += size


def masters(m):
    return [v.rstrip(b'\0').decode('utf-8', 'replace') for k, v in fields(body(m, 0, *HEAD(m, 0)[1:3]))
            if k == b'MAST']


def open_map(path):
    f = path.open('rb')
    return f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)


def enabled_plugins():
    """Plugins from the MO2 profile, in load order. Empty if there is no profile here."""
    profile = MO2 / 'profiles' / 'Default'
    try:
        order = (profile / 'plugins.txt').read_text('utf-8-sig').splitlines()
        mods = (profile / 'modlist.txt').read_text('utf-8-sig').splitlines()
    except OSError:
        return []
    found = {}
    for folder in [MO2 / 'overwrite'] + [MO2 / 'mods' / s[1:] for s in mods if s.startswith('+')] + [DATA]:
        if folder.is_dir():
            for p in folder.iterdir():
                if p.suffix.lower() in ('.esm', '.esp', '.esl'):
                    found.setdefault(p.name.lower(), p)
    return [found[s[1:].lower()] for s in order if s.startswith('*') and s[1:].lower() in found]


def official():
    names = [p for p in DATA.glob('*.esm') if not p.name.lower().startswith('blueprintships')]
    names.sort(key=lambda p: (p.name.lower() != 'starfield.esm', p.name.lower()))
    return names


def global_id(form, own, names):
    """(plugin, local id) for a raw form ID, so IDs from different files can be compared."""
    k = form >> 24
    return (names[k].lower() if k < len(names) else own.lower()), form & 0xFFFFFF


def bodies(data):
    """(collision layer, motion type, mass) for every Havok body. Motion type 2 is dynamic."""
    out, at = [], 0
    while (at := data.find(b'TAG0', at)) >= 0:
        def section(tag):
            p = data.index(tag, at)
            return data[p + 4:p - 4 + (struct.unpack_from('>I', data, p - 4)[0] & 0xFFFFFF)]
        values, items = section(b'DATA'), list(struct.iter_unpack('<III', section(b'ITEM')))
        if b'mass' not in section(b'FST1').split(b'\0'):
            raise ValueError('unexpected physics layout')
        _, start, count = items[struct.unpack_from('<I', values, 56)[0]]
        for i in range(start, start + 192 * count, 192):
            out.append((struct.unpack_from('<I', values, i + 16)[0] & 127, values[i + 40], struct.unpack_from('<f', values, i + 112)[0]))
        at += 4
    return out


def physics(data):
    """'layer/motion' pairs with a count, e.g. '4/2x1', and the total mass."""
    try:
        found = bodies(data)
    except Exception as error:
        return 'unread:' + type(error).__name__, 0.0
    pairs = collections.Counter('%d/%d' % (layer, motion) for layer, motion, _ in found)
    return ' '.join('%sx%d' % kv for kv in sorted(pairs.items())) or 'none', round(sum(x[2] for x in found), 2)


def survey(path, archive):
    """Every base object, how often it is placed, cell names, and each reference in the Lodge."""
    f, m = open_map(path)
    with f, m:
        base, raw, uses, cells, lodge = {}, {}, collections.Counter(), {}, []
        for sig, a, b in top_groups(m):
            if sig in KINDS:
                i = a + 24
                while i < b:
                    tag, size, flags, form = HEAD(m, i)
                    if tag == b'GRUP':
                        i += 24
                        continue
                    d = {}
                    for k, v in fields(body(m, i, size, flags)):
                        d.setdefault(k, v)
                    text = lambda k: d.get(k, b'').rstrip(b'\0').decode('utf-8', 'replace')
                    base[form] = [tag.decode(), text(b'EDID'), text(b'MODL').lower().replace('/', '\\')]
                    if tag == b'STAT':
                        raw[form] = m[i:i + 24 + size]
                    i += 24 + size
            elif sig in PLACED:
                i, cell = a + 24, 0
                while i + 24 <= b:
                    tag, size, flags, form = HEAD(m, i)
                    if tag == b'GRUP':
                        if U32(m, i + 12)[0] in (6, 8, 9, 10):
                            cell = flags
                        i += 24
                        continue
                    if tag == b'REFR':
                        data = None
                        if not flags & 0x40000 and m[i + 24:i + 30] == b'NAME\4\0':
                            what = U32(m, i + 30)[0]
                        else:
                            data = body(m, i, size, flags)
                            what = next((U32(v)[0] for k, v in fields(data) if k == b'NAME' and len(v) == 4), 0)
                        uses[what] += 1
                        if cell == LODGE:
                            parts = list(fields(data if data is not None else body(m, i, size, flags)))
                            spot = next((struct.unpack('<6f', v[:24]) for k, v in parts if k == b'DATA' and len(v) >= 24), (0,) * 6)
                            lodge.append('%08X\t%08X\t%X\t%s\t%s' % (form, what, flags, ' '.join('%.2f' % x for x in spot[:3]),
                                                                  ' '.join(k.decode('latin1') for k, _ in parts)))
                    elif tag == b'CELL':
                        name = next((v for k, v in fields(body(m, i, size, flags)) if k == b'EDID'), None)
                        if name:
                            cells[form] = name.rstrip(b'\0').decode('utf-8', 'replace')
                    i += 24 + size
    archive.writestr('lodge.tsv', '\n'.join(lodge) + '\n')
    archive.writestr('cells.tsv', ''.join('%08X\t%s\n' % kv for kv in sorted(cells.items())))
    return base, raw, uses


def scan_plugin(path, archive, bases, refs, log, raw_groups):
    """List every placed reference whose base is a candidate."""
    f, m = open_map(path)
    with f, m:
        names = masters(m)
        own = path.name
        rows, combos, count = [], {}, 0
        tops = list(top_groups(m))
        for sig, a, b in tops:
            if sig not in PLACED:
                continue
            i, cell = a + 24, 0
            while i + 24 <= b:
                tag, size, flags, form = HEAD(m, i)
                if tag == b'GRUP':
                    if U32(m, i + 12)[0] in (6, 8, 9, 10):
                        cell = flags
                    i += 24
                    continue
                if tag == b'REFR':
                    count += 1
                    if not flags & 0x40000 and m[i + 24:i + 30] == b'NAME\4\0':
                        base = U32(m, i + 30)[0]
                        raw = None
                    else:
                        raw = body(m, i, size, flags)
                        base = next((U32(v)[0] for k, v in fields(raw) if k == b'NAME' and len(v) == 4), 0)
                    where = global_id(form, own, names)
                    if global_id(base, own, names) in bases or where in refs:
                        refs.add(where)
                        if raw is None:
                            raw = body(m, i, size, flags)
                        tags = tuple(k.decode('latin1') for k, _ in fields(raw))
                        n = combos.setdefault(tags, len(combos))
                        rows.append('%08X\t%08X\t%X\t%08X\t%d' % (form, base, flags, cell, n))
                i += 24 + size
        if rows or raw_groups:
            archive.writestr('placed/%s.tsv' % own, '\n'.join(rows) + '\n')
            archive.writestr('placed/%s.json' % own, json.dumps({
                'masters': names, 'tags': [' '.join(t) for t in combos], 'refs': count}))
        log.append({'plugin': own, 'size': path.stat().st_size, 'refs': count, 'kept': len(rows)})
        say('%s: %d placed references read, %d kept' % (own, count, len(rows)))


def meshes_from(path, wanted):
    """Yield (path, bytes) for the wanted meshes in a general BA2."""
    with path.open('rb') as f:
        head = f.read(36)
        magic, version, kind, files, names_at = struct.unpack_from('<4sI4sIQ', head)
        if magic != b'BTDX' or kind != b'GNRL' or not names_at:
            return
        first = {2: 32, 3: 36}.get(version, 24)
        lz4 = version == 3 and U32(head, 32)[0] == 3
        f.seek(names_at)
        table, j, hits = f.read(), 0, []
        for n in range(files):
            size = struct.unpack_from('<H', table, j)[0]
            name = table[j + 2:j + 2 + size].lower().replace(b'/', b'\\')
            j += size + 2
            if name.startswith(b'meshes\\') and name[7:] in wanted:
                hits.append((n, name[7:]))
        for n, name in hits:
            f.seek(first + n * 36 + 16)
            at, packed, size = struct.unpack('<QII', f.read(16))
            f.seek(at)
            if packed and lz4:
                continue
            yield name.decode('utf-8', 'replace'), zlib.decompress(f.read(packed)) if packed else f.read(size)


def main():
    if not (DATA / 'Starfield.esm').is_file():
        sys.exit('Starfield.esm was not found in %s. Pass the game folder as the first argument.' % DATA)
    temp = OUT.with_suffix('.part')
    with zipfile.ZipFile(temp, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        say('Reading Starfield.esm')
        base, raw, uses = survey(DATA / 'Starfield.esm', z)
        wanted = {b[2].encode() for f, b in base.items() if b[0] == 'STAT' and uses[f] and b[2].startswith(POOL)}
        say('%d base objects, %d meshes to look up' % (len(base), len(wanted)))
        kinds, movable = {}, {}
        for p in sorted(DATA.glob('Starfield - Meshes*.ba2')):
            for name, blob in meshes_from(p, wanted):
                kinds[name] = physics(blob)
                if kinds[name][0] != 'none':
                    movable[name] = blob
                else:
                    movable.pop(name, None)
            say('%s done, %d meshes read, %d with physics' % (p.name, len(kinds), len(movable)))
        z.writestr('bases.tsv', ''.join('%08X\t%s\t%d\t%s\t%g\n' % (form, '\t'.join(b), uses[form], *kinds.get(b[2], ('', 0)))
                                        for form, b in sorted(base.items())))
        picks = {form for form, b in base.items() if b[0] == 'STAT' and uses[form] and b[2] in movable}
        say('%d static props, placed %d times' % (len(picks), sum(uses[f] for f in picks)))
        z.writestr('stat.bin', b''.join(raw[f] for f in sorted(picks)))
        for name in sorted({base[f][2] for f in picks}):
            z.writestr('meshes/' + name.replace('\\', '/'), movable[name])
        log, refs, bases = [], set(), {('starfield.esm', f) for f in picks}
        plugins = official()
        done = {p.name.lower() for p in plugins}
        for p in plugins + [p for p in enabled_plugins() if p.name.lower() not in done]:
            try:
                scan_plugin(p, z, bases, refs, log, p.name.lower() in done)
            except Exception as error:
                log.append({'plugin': p.name, 'error': repr(error)})
        z.writestr('scan.json', json.dumps({'version': 1, 'plugins': log}))
    temp.replace(OUT)
    say('Done. Wrote %s (%.1f MB)' % (OUT, OUT.stat().st_size / 1e6))


if __name__ == '__main__':
    main()
