"""Reads the archives made by ../../tools/scan_props.py and scan_meshes.py, from statics/scans or the folder in GP_SCANS."""
import os,sys,zipfile,struct,json
from pathlib import Path
MAIN=Path(__file__).resolve().parents[2]/'tools'; sys.path.insert(0,str(MAIN))
from scan_props import fields,body,HEAD
from tag import Tag
from nif import bounds as _bounds
D=Path(os.environ.get('GP_SCANS',Path(__file__).resolve().parents[1]/'scans')); A=zipfile.ZipFile(D/'GrabPropsSF-scan.zip'); B=zipfile.ZipFile(D/'GrabPropsSF-meshes.zip'); NA,NB=set(A.namelist()),set(B.namelist())
def text(d,k): return d.get(k,b'').rstrip(b'\0').decode('utf-8','replace')
def path(d): return text(d,b'MODL').lower().replace('/','\\')
def mesh(p): q='meshes/'+p.replace('\\','/'); return B.read(q) if q in NB else A.read(q)
def records(b,sig):
    i=0
    while i<len(b):
        tag,size,fl,form=HEAD(b,i)
        if tag==b'GRUP': i+=24; continue
        d={}
        for k,v in fields(body(b,i,size,fl)): d.setdefault(k,v)
        yield form,(sig,fl,d); i+=24+size
BASES=dict(records(B.read('stat.bin'),'STAT'))
BASES.update((f,r) for f,r in records(A.read('groups/Starfield.esm/MSTT.bin'),'MSTT') if 'meshes/'+path(r[2]).replace('\\','/') in NA)
MASTERS={}
# An official plugin and a movable prop of its own that tells at run time where it is loaded.
DLC={'ShatteredSpace.esm':(0x0E426A,None),'SFBGS003.esm':(0xF52F,None),'SFBGS00D.esm':(0x011BC6,None),'SFBGS050.esm':(0x09C7C2,None)}
for l in (MAIN.parent/'data/exclusions-dlc.txt').read_text('ascii').splitlines():
    if l[0]=='#': _,n,k,pr,m=l.split('\t'); assert int(pr,16)==DLC[n][0]; DLC[n]=(int(pr,16),m)
def placements():
    """(plugin, [(ref, base, flags, tags)]) for statics and movables, base game first"""
    names=[p for p in dict.fromkeys(n[7:-4] for z in(A,B) for n in z.namelist() if n.startswith('placed/') and n.endswith('.tsv'))]
    for p in sorted(names,key=lambda n:n!='Starfield.esm'):
        out=[]
        for z_ in(A,B):
            if f'placed/{p}.tsv' not in z_.namelist(): continue
            m=json.loads(z_.read(f'placed/{p}.json')); MASTERS[p]=m['masters']; tags=[frozenset(t.split()) for t in m['tags']]
            if p!='Starfield.esm' and (not m['masters'] or m['masters'][0].lower()!='starfield.esm'): continue
            for l in z_.read(f'placed/{p}.tsv').decode().splitlines():
                if l: r,b,fl,c,n=l.split('\t'); out.append((int(r,16),int(b,16),int(fl,16),tags[int(n)]))
        if p in MASTERS: yield p,out
don=A.read('meshes/items/fooddrink_singleitems/all_packaged_consumables/packagedfood_carrot.nif'); i=don.index(b'TAG0')-4
TEMPLATE=don[i:i+Tag(don,i).size]
def bounds(b): return list(_bounds(b))
