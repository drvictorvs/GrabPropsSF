"""Make one loose body from an object that the game builds as a fixed frame with loose drawers.

The frame's collision is a compound of convex parts, which can move as it is. The first drawer's body record is
kept, because it already describes a loose body, and gets the frame's shape. The other bodies, their shapes and
the hinges are removed, which leaves the same structure as the game's own loose utility carts.
"""
import struct
from tag import Tag

BODY = 'hknpPhysicsSystemData::bodyCinfoWithAttachment'


def patches(t):
    """[(type, [offsets in DATA that hold an item index])]"""
    a, end = t.sec['PTCH']
    out = []
    while a + 8 <= end:
        kind, count = struct.unpack_from('<II', t.b, a)
        out.append((kind, list(struct.unpack_from('<%dI' % count, t.b, a + 8))))
        a += 8 + 4 * count
    return out


def field(t, kind, name):
    return next(m[2] for m in t.allm(kind) if m[0] == name)


def spread(lo, hi):
    """Mass distribution of a compound body: a box around it, with the game's 1.5 on the inertia"""
    s = [hi[i] - lo[i] for i in range(3)]
    return ([(hi[i] + lo[i]) / 2 for i in range(3)], s[0] * s[1] * s[2],
            [1.5 / 12 * (s[(i + 1) % 3] ** 2 + s[(i + 2) % 3] ** 2) for i in range(3)])


def section(name, content, leaf=True):
    return struct.pack('>I', (0x40000000 if leaf else 0) | len(content) + 8) + name + content


def frame(blob, mass):
    """blob: the TAG0 of a fixed frame (body 0) and at least one loose drawer (body 1)"""
    t = Tag(blob, 0)
    assert t.size == len(blob)
    items = [list(x) for x in t.it]
    data = bytearray(blob[t.data:t.dataend])
    bodies = next(i for i, x in enumerate(items) if x[0] and t.nm(x[0]) == BODY)
    kind, _, at, count = items[bodies]
    size = t.sz(kind)
    fixed, loose = (t.val(kind, at + j * size) for j in range(2))
    assert count > 1 and fixed['motionType'] == 0 and loose['motionType'] == 2 and loose['collisionFilterInfo'] == 4
    shape = items[fixed['shape'][1]]
    assert t.nm(shape[0]) == 'hknpCompoundShape'
    # body 1 becomes the only one
    at += size
    items[bodies][2:] = [at, 1]
    put = lambda name, form, value: struct.pack_into(form, data, at + field(t, kind, name), value)
    put('shape', '<Q', fixed['shape'][1])
    put('materialId', '<H', fixed['materialId'])
    put('mass', '<f', mass)
    box = t.val(shape[0], shape[2])['aabb']
    center, volume, inertia = spread(box['min'], box['max'])
    m = items[loose['massDistribution'][1]]
    struct.pack_into('<12f', data, m[2] + field(t, m[0], 'massDistribution'), *center, volume, 0, 0, 0, 1, *inertia, 0)
    hinges = items[1][2] + field(t, items[1][0], 'constraintCinfos')
    struct.pack_into('<Q', data, hinges, 0)
    # keep what the root still reaches
    links = {o: p for p, offsets in patches(t) for o in offsets if o != hinges}
    width = {p: 4 if t.sz(p) == 4 else 8 for p in set(links.values())}
    target = lambda o: struct.unpack_from('<I' if width[links[o]] == 4 else '<Q', data, o)[0]
    span = lambda i: (items[i][2], items[i][2] + items[i][3] * t.sz(items[i][0]))
    reached, todo, kept = {0, 1}, [1], set()
    while todo:
        lo, hi = span(todo.pop())
        for o in links:
            if lo <= o < hi:
                kept.add(o)
                if target(o) not in reached:
                    reached.add(target(o))
                    todo.append(target(o))
    order = sorted(reached)
    number = {old: new for new, old in enumerate(order)}
    for o in kept:
        struct.pack_into('<I' if width[links[o]] == 4 else '<Q', data, o, number[target(o)])
    item = b''.join(struct.pack('<III', items[i][0] | items[i][1] << 24, *items[i][2:]) for i in order)
    patch = b''
    for p, offsets in patches(t):
        offsets = [o for o in offsets if o in kept]
        if offsets:
            patch += struct.pack('<II%dI' % len(offsets), p, len(offsets), *offsets)
    a, b = t.sec['DATA']
    c, d = t.sec['INDX']
    out = blob[8:a - 8] + blob[a - 8:a] + bytes(data) + blob[b:c - 8]
    return section(b'TAG0', out + section(b'INDX', section(b'ITEM', item) + section(b'PTCH', patch), False), False)
