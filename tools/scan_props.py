"""Read-only scan of Starfield's movable props for Grab Props SF.

Reads the official plugins and mesh archives, plus the plugins enabled in the MO2
profile, and writes ONE file in the current folder: GrabPropsSF-scan.zip.
Nothing in the game or mod folders is changed. Standard library only.

Usage: python scan_props.py <game folder> [MO2 base folder]
"""
import io, json, mmap, struct, sys, time, zipfile, zlib
from pathlib import Path

GAME = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
MO2 = Path(sys.argv[2]) if len(sys.argv) > 2 else None
OUT = Path.cwd() / 'GrabPropsSF-scan.zip'
DATA = GAME / 'Data'
HEAD = struct.Struct('<4sIII').unpack_from
SUB = struct.Struct('<4sH').unpack_from
U32 = struct.Struct('<I').unpack_from
GROUPS = (b'MSTT', b'MISC', b'KYWD')          # raw copies of these record groups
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
    if MO2 is None:
        return []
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


def scan_plugin(path, archive, bases, refs, log, raw_groups):
    """Copy the record groups, then list every placed reference whose base is a known MSTT."""
    f, m = open_map(path)
    with f, m:
        names = masters(m)
        own = path.name
        rows, combos, count = [], {}, 0
        tops = list(top_groups(m))
        for sig, a, b in tops:
            if sig in GROUPS and raw_groups:
                archive.writestr('groups/%s/%s.bin' % (own, sig.decode()), m[a:b])
            if sig == b'MSTT':
                i = a + 24
                while i < b:
                    tag, size, flags, form = HEAD(m, i)
                    if tag == b'GRUP':
                        i += 24
                        continue
                    bases.add(global_id(form, own, names))
                    i += 24 + size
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


def model_paths(archive_bytes):
    """Every mesh path used by an MSTT group."""
    i, out = 24, set()
    while i < len(archive_bytes):
        tag, size, flags, form = HEAD(archive_bytes, i)
        if tag == b'MSTT':
            for k, v in fields(body(archive_bytes, i, size, flags)):
                if k == b'MODL':
                    out.add(v.rstrip(b'\0').lower().replace(b'/', b'\\'))
            i += 24 + size
        else:
            i += 24
    return out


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
    log, bases, refs, wanted = [], set(), set(), set()
    temp = OUT.with_suffix('.part')
    with zipfile.ZipFile(temp, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        base_game = official()
        done = {p.name.lower() for p in base_game}
        for p in base_game:
            say('Reading ' + p.name)
            scan_plugin(p, z, bases, refs, log, True)
        for p in enabled_plugins():
            if p.name.lower() in done:
                continue
            try:
                scan_plugin(p, z, bases, refs, log, False)
            except Exception as error:
                log.append({'plugin': p.name, 'error': repr(error)})
        for p in base_game:
            name = 'groups/%s/MSTT.bin' % p.name
            if name in z.namelist():
                wanted |= model_paths(z.read(name))
        say('%d mesh paths to look up' % len(wanted))
        meshes, source = {}, {}
        archives = sorted(DATA.glob('Starfield - Meshes*.ba2')) + sorted(
            p for p in DATA.glob('*.ba2') if p.name.lower().split(' - ')[-1].startswith('main'))
        for p in archives:
            before = len(source)
            for name, blob in meshes_from(p, wanted):
                meshes[name], source[name] = blob, p.name      # later archives win, as in the game
            say('%s: %d new meshes' % (p.name, len(source) - before))
        for name in sorted(meshes):
            z.writestr('meshes/' + name.replace('\\', '/'), meshes[name])
        z.writestr('scan.json', json.dumps({
            'version': 1, 'plugins': log, 'mesh_source': source,
            'missing': sorted(w.decode('utf-8', 'replace') for w in wanted if w.decode('utf-8', 'replace') not in meshes)}))
    temp.replace(OUT)
    say('Done. Wrote %s (%.1f MB)' % (OUT, OUT.stat().st_size / 1e6))


if __name__ == '__main__':
    main()
