"""Build the meshes of objects that are fixed in the game, with a body that can move.

Usage: python tools/meshes.py         (reads both scan archives from scans/, see tools/source.py)
Writes dist/Data/meshes/grabpropssf. The release includes the results.
"""
import csv, re, shutil
from source import ROOT, TEMPLATE, bounds, mesh
from statics_rules import DONORS, FRAME_MASS, FRAMES, TOP
from frame import frame
from mesh import loose
from nifedit import Nif
from make_items import own_mesh


def limits(row, a):
    """Bounds of the body: a rim that goes around the next object in a stack is left out"""
    a = list(a)
    for pattern, height in TOP:
        if re.fullmatch(pattern, row['EditorID']):
            a[5] = height
    return a


def main():
    folder = ROOT / 'dist/Data/meshes'
    shutil.rmtree(folder / 'grabpropssf', ignore_errors=True)
    done = set()
    for row in csv.DictReader((ROOT / 'data/statics.tsv').read_text('ascii').splitlines(), delimiter='\t'):
        name = own_mesh(row)
        if not row['Body'] or name in done:
            continue
        done.add(name)
        b = mesh(row['Mesh'])
        if row['Body'] == 'game':
            b = loose(b, None, None, None, mesh(DONORS[row['Mesh']]))
        elif row['Body'] == 'frame':
            source = Nif(mesh(FRAMES[row['Mesh']]))
            block = source.data(source.find('bhkPhysicsSystem')[0])
            b = loose(b, None, None, None, body=frame(block[4:], FRAME_MASS))
        else:
            b = loose(b, limits(row, bounds(b)), float(row['Body']), TEMPLATE)
        out = folder / name.replace('\\', '/')
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b)
    print('%d meshes in %s' % (len(done), folder))


if __name__ == '__main__':
    main()
