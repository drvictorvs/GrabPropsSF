"""Check the built meshes and master against their sources."""
import sys,csv,struct,re,hashlib
from pathlib import Path
from collections import Counter
R=Path(__file__).resolve().parent; sys.path[:0]=[str(R),str(R/'tools')]
from source import *; from mesh import *; from nifedit import Nif; from tag import Tag; from rules import DONORS,TOP; from make import outpath
rows=list(csv.DictReader((R/'data/statics.tsv').open(encoding='ascii'),delimiter='\t')); bad=[]; C=Counter()
def tree(b):
    n=Nif(b); out=[]; cols=[]
    def go(k,where):
        x=n.data(k); e=extras(x); o=8+4*e; nm=n.str(struct.unpack_from('<i',x)[0]); ex=[n.kind(struct.unpack_from('<i',x,8+4*j)[0]) for j in range(e)]
        if n.kind(k)=='BSGeometry':
            sh=struct.unpack_from('<i',x,o+108)[0]; y=n.data(sh); out.append((where,nm,n.kind(sh),n.str(struct.unpack_from('<i',y)[0]),ex,x[o+8:o+60],hashlib.md5(x[o+116:]).digest())); return
        out.append((where,nm,None,None,ex,x[o+8:o+60],None)); cols.append(struct.unpack_from('<i',x,o+60)[0])
        for j in range(struct.unpack_from('<I',x,o+64)[0]):
            c=struct.unpack_from('<i',x,o+68+4*j)[0]
            if c>=0: go(c,where+'/'+nm)
    go(0,''); return n,out,cols
seen=set()
for r in rows:
    out=outpath(r)
    if not r['Body'] or out in seen: continue
    seen.add(out); a=mesh(r['Mesh']); b=(R/'mod/meshes'/out.replace('\\','/')).read_bytes(); na,ta,ca=tree(a); n,tb,cb=tree(b); say=lambda *w: bad.append((r['EditorID'],*w))
    if ta!=tb: say('parts differ')
    if len(b)-n.foot!=len(a)-na.foot: say('end')
    c=n.find('bhkNPCollisionObject'); p=n.find('bhkPhysicsSystem')
    if len(c)!=1 or len(p)!=1 or [x for x in cb if x!=-1]!=c or cb[0]!=c[0]: say('collision',c,p,cb)
    if struct.unpack_from('<iHiI',n.data(c[0]))!=(0,128,p[0],0): say('collision object')
    if [struct.unpack_from('<iI',n.data(k))[1] for k in n.find('BSXFlags')]!=[66]: say('bsx')
    d=n.data(p[0]); 
    if struct.unpack_from('<I',d)[0]+4!=len(d): say('physics size')
    if r['Body']=='game':
        m=Nif(mesh(DONORS[r['Mesh']])); C['game shape']+=1
        if m.data(m.find('bhkPhysicsSystem')[0])!=d: say('not the donor')
        x=bounds(mesh(DONORS[r['Mesh']])); y=bounds(b)
        if max(abs(u-v) for u,v in zip(x,y))>.03: say('donor size')
    else:
        t=Tag(b,b.index(b'TAG0')-4); x=[i for i in t.it if i[0]]; v=t.val(x[3][0],x[3][2]); o=t.val(x[4][0],x[4][2])['obb']; e=list(bounds(b)); C['box']+=1
        for rx,z in TOP:
            if re.fullmatch(rx,r['EditorID']): e[5]=z; C['trimmed']+=1
        g=[o[12+i]-o[3+4*i]-RADIUS for i in range(3)]+[o[12+i]+o[3+4*i]+RADIUS for i in range(3)]
        if max(abs(u-w) for u,w in zip(g,e))>1e-3: say('box size',g,e)
        if v['motionType']!=2 or v['collisionFilterInfo']!=4 or abs(v['mass']-float(r['Body']))>.01 or not 1<=v['mass']<=45: say('body',v['motionType'],v['mass'])
files={str(p.relative_to(R/'mod/meshes')).replace('/','\\') for p in (R/'mod/meshes').rglob('*.nif')}
if files!=seen: bad.append(('files',files^seen))
# master
e=(R/'mod/GrabStaticsSF.esm').read_bytes(); ids={}; i=24+struct.unpack_from('<I',e,4)[0]
while i<len(e):
    k,s,g=struct.unpack_from('<4sI4s',e,i); assert k==b'GRUP'; end=i+s; i+=24
    while i<end:
        k,s,fl,f=struct.unpack_from('<4sIII',e,i); d={}; q=i+24
        while q<i+24+s: kk,z=struct.unpack_from('<4sH',e,q); d[kk]=e[q+6:q+6+z]; q+=6+z
        assert k==g and q==i+24+s and f>>24==1 and f&0xffffff not in ids; ids[f&0xffffff]=(k.decode(),d); i=q
for r in rows:
    for k,sig in(('Item','MISC'),('Container','CONT')):
        if not r[k]: continue
        s,d=ids.pop(int(r[k],16)); 
        if s!=sig or d[b'MODL'][:-1].decode()!=outpath(r) or d[b'FULL'][:-1].decode()!=r['Name'] or b'MOLM' in d and d[b'MOLM']!=BASES[int(r['BaseID'],16)][2][b'MOLM']: bad.append((r['EditorID'],'record'))
print(len(rows),'kinds,',len(seen),'meshes',dict(C),'| records left over',len(ids),'| problems',bad[:10],len(bad))
