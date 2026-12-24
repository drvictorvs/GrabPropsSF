"""Just enough of a Starfield NIF reader: physics bodies and model bounds."""
from struct import unpack_from, iter_unpack


def bodies(data):
    """(collision layer, motion type, mass) for every Havok body. Motion type 2 is dynamic."""
    out, at = [], 0
    while (at := data.find(b'TAG0', at)) >= 0:
        def section(tag):
            p = data.index(tag, at)
            return data[p + 4:p - 4 + (unpack_from('>I', data, p - 4)[0] & 0xFFFFFF)]
        values, items = section(b'DATA'), list(iter_unpack('<III', section(b'ITEM')))
        if b'mass' not in section(b'FST1').split(b'\0'):
            raise ValueError('unexpected physics layout')
        _, start, count = items[unpack_from('<I', values, 56)[0]]
        for i in range(start, start + 192 * count, 192):
            out.append((unpack_from('<I', values, i + 16)[0] & 127, values[i + 40], unpack_from('<f', values, i + 112)[0]))
        at += 4
    return out


def bounds(data):
    """Model-space box from the scene graph and each BSGeometry's stored bounds."""
    i = data.index(b'\n') + 1
    count, version = unpack_from('<II', data, i + 9)
    i += 17
    short = lambda p: p + 1 + data[p]
    i = short(i) + (4 if version > 130 else 0)
    i = short(short(i))
    names, i = [], i
    kinds = unpack_from('<H', data, i)[0]
    i += 2
    for _ in range(kinds):
        n = unpack_from('<I', data, i)[0]
        names.append(data[i + 4:i + 4 + n])
        i += 4 + n
    kind = [names[k & 0x7FFF] for k in unpack_from('<%dH' % count, data, i)]
    i += 2 * count
    sizes = unpack_from('<%dI' % count, data, i)
    i += 4 * count
    strings = unpack_from('<I', data, i)[0]
    i += 8
    for _ in range(strings):
        i += 4 + unpack_from('<I', data, i)[0]
    i += 4 + 4 * unpack_from('<I', data, i)[0]
    nodes = {}
    for n in range(count):
        if kind[n] in (b'NiNode', b'BSFadeNode', b'BSGeometry'):
            p = i + 8 + 4 * unpack_from('<I', data, i + 4)[0] + 8
            place = unpack_from('<13f', data, p)
            p += 56
            geometry = kind[n] == b'BSGeometry'
            nodes[n] = place, unpack_from('<6f', data, p + 16) if geometry else unpack_from(
                '<%di' % unpack_from('<I', data, p)[0], data, p + 4), geometry
        i += sizes[n]
    points = []

    def walk(n, chain):
        if n not in nodes:
            return
        place, rest, geometry = nodes[n]
        chain = [place] + chain
        if not geometry:
            for child in rest:
                walk(child, chain)
            return
        for corner in range(8):
            v = [rest[a] + (rest[a + 3] if corner >> a & 1 else -rest[a + 3]) for a in range(3)]
            for t in chain:
                v = [t[r] + t[12] * sum(t[3 + r * 3 + c] * v[c] for c in range(3)) for r in range(3)]
            points.append(v)
    walk(0, [])
    return [min(p[a] for p in points) for a in range(3)] + [max(p[a] for p in points) for a in range(3)]
