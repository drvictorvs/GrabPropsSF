"""Extend data/items.tsv and rebuild both exclusion lists from a scan_props.py archive.

Usage: python tools/catalog.py GrabPropsSF-scan.zip
Rows already in items.tsv are never changed, moved or removed: their local IDs are in saves.
"""
import csv, json, re, sys, zipfile
from struct import iter_unpack, pack, unpack
from pathlib import Path
from scan_props import HEAD, body, fields
from nif import bodies, bounds

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = 'LocalID BaseID EditorID Name Mass Mesh Bounds Materials Flags Keywords Plugin'.split()
# A placement carrying any of these has a script, link, enable parent, pack-in, ship or workshop role.
ROLES = set('VMAD XLKR XESP XACT XATR XTEL XPRM XAPD XAPR XEMI XALP XWPK XLKT XPCK XPCS XALG XBPO XLRT XGDS XBSD BFCB'.split())
JUNK, PERSISTENT, OFF = 0x65BC, 0x400, 0x820
# Official plugins whose own placements get an exclusion list, with a form that identifies each at run time.
DLC = {'ShatteredSpace.esm': 0x0E426A, 'SFBGS003.esm': 0xF52F, 'SFBGS00D.esm': 0x011BC6, 'SFBGS050.esm': 0x09C7C2}
# Editor ID pattern, item name, inventory mass. First match wins; no match means the prop is left alone.
NEW = [
    ('AK_Fuel_Tank|GenFuelTank', 'Fuel Tank', 5),
    ('AK_Skeleton_Alien_Bone', 'Alien Bone', 1), ('AK_Skeleton_Alien_Pelvis', 'Alien Pelvis', 3),
    ('AK_Skeleton_Alien_Skull01', 'Large Alien Skull', 6), ('AK_Skeleton_Alien_Skull_Frilled', 'Frilled Alien Skull', 1.5),
    ('AK_Skeleton_Alien_Skull_Elongated', 'Elongated Alien Skull', 1.5), ('AK_Skeleton_Alien_Skull', 'Alien Skull', 1.5),
    ('AK_Tool_Agriculture', 'Farming Tool', 1.5),
    *[('Food_PH_' + k, 'Packaged ' + v, 1) for k, v in dict(Carrot='Carrots', Celery='Celery', Grapes='Grapes',
        Lettuce='Lettuce', Onion='Onions', Orange='Oranges', Peach='Peaches', Pear='Pears', Plum='Plums',
        Potato='Potatoes', Tomato='Tomatoes', Watermelon='Watermelon').items()],
    ('Ak_FieldDesk_Bin', 'Field Desk Bin', 1),
    ('BarCocktailStation_Ice', 'Ice Cubes', .05), ('BarCocktailStation_Juice', 'Juice Mix Bottle', .5),
    ('CoffeeMaker', 'Coffee Maker', 3.5),
    ('BioHazardBox01_lid', 'Biohazard Box Lid', .5), ('BioHazardBox01_open', 'Open Biohazard Box', 2),
    ('BioHazardBucket', 'Biohazard Bucket', .5), ('BioHazardCanister', 'Biohazard Canister', 1),
    ('CanisterStackable', 'Stackable Canister', 1.5), ('GenericCanister_0[12]', 'Canister', 1),
    ('GenericCanister', 'Large Canister', 2),
    ('WasteBarrelDrum_Lid', 'Barrel Lid', 1.5), ('WasteBarrelDrum_Open01$', 'Open Barrel', 10),
    ('WasteOrganicBarrelDrum_Lid', 'Organic Waste Barrel Lid', 1.5), ('WasteOrganicBarrelDrum', 'Open Organic Waste Barrel', 10),
    *[('Octopede' + k, 'Octopede ' + v, w) for k, v, w in [('Arm', 'Arm', 3), ('Claw', 'Claw', 2), ('Guts', 'Guts', 2),
        ('Head', 'Head', 2), ('Mandible', 'Mandible', 1), ('UpperLeg', 'Upper Leg', 3)]],
    ('Exotic_MS_LightAnalyzer', 'Light Analyzer', 1.5),
    ('FoundJunk0[123]', 'Salvaged Cushion', .5), ('FoundJunk04', 'Salvaged Drawer', 1.5),
    ('FoundJunk05', 'Salvaged Pouch', .5), ('FoundJunk06', 'Salvaged Computer', 4),
    *[('MS_Skeleton_Human_' + k, 'Human ' + v, w) for k, v, w in [('Arm', 'Arm Bones', .4), ('FullLeg', 'Leg Bones', .8),
        ('Hand', 'Hand Bones', .2), ('Jaw', 'Jawbone', .1), ('Ribcage', 'Rib Cage', .8),
        ('ShoulderBlade', 'Shoulder Blade', .2), ('Skull', 'Skull', .5), ('UpperLeg', 'Thigh Bone', .4)]],
    ('Incubator', 'Incubator', 5), ('BloodAnalyzer', 'Blood Analyzer', 5),
    ('LuggyBot_Set_Large', 'Large Luggage Case', 5), ('LuggyBot_Set_Small', 'Luggage Case', 4),
    ('MedicalIVStand', 'IV Stand', 3), ('MedSampler', 'Medical Sampler', 4),
    ('Microwave', 'Microwave', 6), ('PortableStovetop', 'Portable Stovetop', 6), ('Toaster', 'Toaster', 2),
    ('JuiceMixerParts', 'Juice Mixer Part', .5), ('JuiceMixer', 'Juice Mixer', 2),
    ('MedicalGenCart02_Bin', 'Medical Cart Bin', .8), ('MedicalGenCart02_Tray', 'Medical Cart Tray', .4),
    ('MedicalPatientMonitorDesk', 'Desktop Patient Monitor', 3), ('MedicalPatientMonitorStand', 'Patient Monitor Stand', 5),
    ('MedicalPatientMonitor', 'Patient Monitor', 7),
    ('Neon_AuroraCargoContainer', 'Aurora Cargo Container', 8), ('PaperTowel_Holder', 'Paper Towel Holder', .5),
    ('PortableLightFixture', 'Portable Light Fixture', .5), ('RadiologySlidesSingle', 'Radiology Slide', .3),
    ('Napkin', 'Napkin', .05), ('SpecimenContainerControlPanel', 'Specimen Control Panel', 3),
    ('Canisterhookah_Container', 'Hookah Container', .3),
    *[('Terrormorph_Part_' + k, 'Terrormorph ' + v, w) for k, v, w in [('Arm', 'Arm', 3), ('Body', 'Body Part', 6),
        ('Egg', 'Egg', 1), ('Footclaw', 'Claw', .5), ('Foot', 'Foot', 2), ('Head', 'Head', 5)]],
    ('Trashbin_Wall01_Bagfloor', 'Empty Trash Bag', .1), ('UVIrradiator01_Bulb', 'UV Lamp Tube', .3),
    ('SFBGS001_CremationUrn', 'Cremation Urn', 1), ('SFBGS001_GroatHorn', 'Groat Horn', 2),
    ('SFBGS001_TrashBag', 'Trash Bag', 1.5), ('SFBGS001_Cart_02', 'Hand Truck', 5), ('SFBGS001_Utility', 'Utility Cart', 8),
    ('SFBGS001_StorageBinA', 'Storage Bin', 1), ('SFBGS001_Crate_Merch', 'Merchandise Crate', 5),
    *[('SFBGS001_GroatPart_' + k, 'Groat ' + k.rstrip('s').replace('Feet', 'Foot'), w) for k, w in [('Leg', 2), ('Feet', 1), ('Tail', 1)]],
    ('SFBGS001_FloodLamp', 'Handheld Flood Lamp', .6),
    *[('SFBGS050_TerranArmada_RobotPart01_' + k, 'Terran Robot ' + k, w) for k, w in
        [('Arm', 2), ('Head', 2), ('Hand', .5), ('Foot', 1), ('Torso', 6), ('Leg', 3)]],
]


def text(value):
    return value.rstrip(b'\0').decode('utf-8', 'replace')


class Scan:
    def __init__(self, path):
        self.zip = zipfile.ZipFile(path)
        self.names = set(self.zip.namelist())
        self.info = json.loads(self.zip.read('scan.json'))
        self.plugins = [p['plugin'] for p in self.info['plugins'] if 'placed/%s.tsv' % p['plugin'] in self.names]

    def movables(self, plugin):
        raw, i = self.zip.read('groups/%s/MSTT.bin' % plugin), 24
        while i < len(raw):
            tag, size, flags, form = HEAD(raw, i)
            if tag == b'MSTT':
                yield form, flags, dict(fields(body(raw, i, size, flags)))
            i += 24 if tag == b'GRUP' else 24 + size

    def placed(self, plugin):
        """((plugin, local ID), base in the same form, flags, field names)"""
        meta = json.loads(self.zip.read('placed/%s.json' % plugin))
        tags, order = [set(t.split()) for t in meta['tags']], [m.lower() for m in meta['masters']]
        def key(form):
            top = form >> 24
            local = form & (0xFFFF if top == 0xFD else 0xFFF if top == 0xFE else 0xFFFFFF)
            return (order[top] if top < len(order) else plugin.lower()), local
        for line in self.zip.read('placed/%s.tsv' % plugin).decode().splitlines():
            if line:
                form, base, flags, _, combo = line.split('\t')
                yield key(int(form, 16)), key(int(base, 16)), int(flags, 16), tags[int(combo)]

    def mesh(self, path):
        name = 'meshes/' + path.replace('\\', '/')
        return self.zip.read(name) if name in self.names else None


def new_rows(scan, known):
    for plugin in ('Starfield.esm', 'ShatteredSpace.esm', 'SFBGS050.esm'):
        for form, flags, d in sorted(scan.movables(plugin), key=lambda x: x[0]):
            editor, path = text(d.get(b'EDID', b'')), text(d.get(b'MODL', b'')).lower().replace('/', '\\')
            dlc = plugin != 'Starfield.esm'
            if (not dlc and form in known) or (dlc and path in known):
                continue
            rule = next((r for r in NEW if re.match(r[0], editor, re.I)), None)
            mesh = scan.mesh(path)
            # Same record rule as before: plain flags, no script, no destruction data.
            if not rule or not mesh or flags or d.get(b'DATA') != b'\4' or b'VMAD' in d or b'DEST' in d:
                continue
            parts = bodies(mesh)
            if not parts or any(layer != 4 or motion != 2 for layer, motion, _ in parts) or sum(p[2] for p in parts) > 70:
                continue
            box = d[b'OBND'] if any(d[b'OBND']) else pack('<6f', *bounds(mesh))
            low_high = unpack('<6f', box)
            x, y, z = (low_high[i + 3] - low_high[i] for i in range(3))
            if max(x, y, z) > 2.05 or x * y * z > 1.2:          # nothing bulkier than a large stepladder
                continue
            keys = [k for k, in iter_unpack('<I', d.get(b'KWDA', b''))]
            keys = [k for k in keys if k < 0x1000000 and k != JUNK] + [JUNK]
            yield dict(BaseID='%08X' % (form & 0xFFFFFF if dlc else form), EditorID=editor, Name=rule[1], Mass='%g' % rule[2],
                       Mesh=path, Bounds=box.hex(), Materials='' if dlc else d.get(b'MOLM', b'').hex(),
                       Flags='' if dlc else d.get(b'XFLG', b'').hex(), Keywords=','.join('%08X' % k for k in keys),
                       Plugin=plugin if dlc else '')


def exclusions(scan, rows):
    """Placements to leave alone, judged across every plugin in the scanned load order."""
    meshes = {r['Mesh'] for r in rows}
    bases = {('starfield.esm', int(r['BaseID'], 16)) for r in rows if not r['Plugin']}
    owners = {'starfield.esm'} | {p.lower() for p in DLC}
    for plugin in DLC:                                        # DLC bases convert by mesh path
        for form, _, d in scan.movables(plugin):
            if text(d.get(b'MODL', b'')).lower().replace('/', '\\') in meshes and form >> 24:
                bases.add((plugin.lower(), form & (0xFFFF if form >> 24 == 0xFD else 0xFFFFFF)))
    home, skip = {}, set()
    for plugin in scan.plugins:
        for ref, base, flags, tags in scan.placed(plugin):
            if ref[0] not in owners:
                continue
            if ref[0] == plugin.lower() and base in bases:
                home[ref] = base
            elif ref not in home:
                continue
            if tags & ROLES or flags & (PERSISTENT | OFF if ref[0] != plugin.lower() else PERSISTENT) or base != home[ref]:
                skip.add(ref)
    return home, skip


def main():
    scan = Scan(sys.argv[1])
    source = ROOT / 'data/items.tsv'
    rows = list(csv.DictReader(source.read_text('ascii').splitlines(), delimiter='\t'))
    for r in rows:
        r['Plugin'] = r.get('Plugin') or ''
    before = len(rows)
    known = {int(r['BaseID'], 16) for r in rows if not r['Plugin']} | {r['Mesh'] for r in rows}
    statics = csv.DictReader((ROOT / 'data/statics.tsv').read_text('ascii').splitlines(), delimiter='\t')
    used = [int(r['LocalID'], 16) for r in rows] + [int(r[k], 16) for r in statics for k in ('Item', 'Container') if r[k]]
    for free, row in enumerate(new_rows(scan, known), max(used) + 1):   # one number range for both tables
        assert free <= 0xFFF
        row['LocalID'] = '%03X' % free
        rows.append(row)
    source.write_text('\n'.join(['\t'.join(COLUMNS)] + ['\t'.join(r[c] for c in COLUMNS) for r in rows]) + '\n', 'ascii')

    home, skip = exclusions(scan, rows)
    old = {int(s, 16) for s in (ROOT / 'data/exclusions.txt').read_text().split()}
    base = sorted(old | {i for owner, i in skip if owner == 'starfield.esm'})
    (ROOT / 'data/exclusions.txt').write_text(''.join('%08X\n' % i for i in base), 'ascii')
    dlc = []
    for plugin, probe in DLC.items():
        path = next(text(d[b'MODL']).lower().replace('/', '\\') for f, _, d in scan.movables(plugin)
                    if f >> 24 and f & (0xFFFF if f >> 24 == 0xFD else 0xFFFFFF) == probe)
        refs = sorted(i for owner, i in skip if owner == plugin.lower())
        medium = any(f >> 24 == 0xFD for f, _, _ in scan.movables(plugin))
        dlc += ['#\t%s\t%s\t%06X\t%s' % (plugin, 'medium' if medium else 'full', probe, path)] + ['%06X' % i for i in refs]
    (ROOT / 'data/exclusions-dlc.txt').write_text('\n'.join(dlc) + '\n', 'ascii')

    print('%d items (%d new), %d meshes' % (len(rows), len(rows) - before, len({r['Mesh'] for r in rows})))
    for owner in ['starfield.esm'] + [p.lower() for p in DLC]:
        print('  %-20s %6d placements, %5d excluded' % (owner, sum(k[0] == owner for k in home), sum(k[0] == owner for k in skip)))


if __name__ == '__main__':
    main()
