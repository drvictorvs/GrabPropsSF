import zipfile,struct,sys,json
sys.path.insert(0,'/home/claude/scan')
from scan_props import fields,body,HEAD
from collections import Counter,defaultdict
from nifedit import Nif
from tag import Tag
W=zipfile.ZipFile('/mnt/user-data/uploads/outputs/GrabPropsSF-meshes.zip')
def nif(p): return W.read('meshes/'+p.replace('\\','/'))
S={}
b=W.read('stat.bin');i=0
while i<len(b):
    tag,size,fl,form=HEAD(b,i); d={}
    for k,v in fields(body(b,i,size,fl)): d.setdefault(k,v)
    S[form]=(fl,d); i+=24+size
def txt(d,k): return d.get(k,b'').rstrip(b'\0').decode('utf-8','replace')
def path(d): return txt(d,b'MODL').lower().replace('/','\\')
L=[l.split('\t') for l in W.read('lodge.tsv').decode().splitlines() if l]
