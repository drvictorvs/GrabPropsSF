import zipfile,json,struct,zlib,csv,re,sys
from collections import Counter,defaultdict
sys.path.insert(0,'/home/claude/scan')
from scan_props import fields,body,HEAD
Z=zipfile.ZipFile('/mnt/user-data/uploads/outputs/GrabPropsSF-scan.zip')
SCAN=json.loads(Z.read('scan.json'))
NAMES=set(Z.namelist())
def group(plugin,sig):
    b=Z.read(f'groups/{plugin}/{sig}.bin'); i=24
    while i<len(b):
        tag,size,flags,form=HEAD(b,i)
        if tag==b'GRUP': i+=24; continue
        yield form,flags,list(fields(body(b,i,size,flags))); i+=24+size
def path_of(d): return d.get(b'MODL',b'').rstrip(b'\0').decode('utf-8','replace').lower().replace('/','\\')
def edid(d): return d.get(b'EDID',b'').rstrip(b'\0').decode('utf-8','replace')
def placed(plugin):
    meta=json.loads(Z.read(f'placed/{plugin}.json')); tags=[t.split(' ') for t in meta['tags']]
    for l in Z.read(f'placed/{plugin}.tsv').decode().splitlines():
        if l:
            f,b,fl,c,n=l.split('\t'); yield int(f,16),int(b,16),int(fl,16),int(c,16),tags[int(n)]
def masters(plugin): return json.loads(Z.read(f'placed/{plugin}.json'))['masters']
OLD=list(csv.DictReader(open('/home/claude/src020/GrabPropsSF/data/items.tsv'),delimiter='\t'))
MSTT={f:(fl,dict(d),d) for f,fl,d in group('Starfield.esm','MSTT')}
