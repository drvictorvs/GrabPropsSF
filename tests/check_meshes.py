"""Compare the meshes built by tools/meshes.py with their sources. Needs the scan archives in scans/."""
import sys,csv,struct,re,hashlib
from pathlib import Path
from collections import Counter
R=Path(__file__).resolve().parents[1]; sys.path[:0]=[str(R),str(R/'tools')]
from source import *; from mesh import *; from nifedit import Nif; from tag import Tag; from statics_rules import DONORS,FRAMES,FRAME_MASS,TOP; from make_items import own_mesh as outpath
OUT=R/'dist/Data/meshes'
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
    seen.add(out); a=mesh(r['Mesh']); b=(OUT/out.replace('\\','/')).read_bytes(); na,ta,ca=tree(a); n,tb,cb=tree(b); say=lambda *w: bad.append((r['EditorID'],*w))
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
    elif r['Body']=='frame':                                   # the frame's shape, unchanged, on one loose body
        m=mesh(FRAMES[r['Mesh']]); C['frame']+=1; s,t=Tag(m,m.index(b'TAG0')-4),Tag(b,b.index(b'TAG0')-4)
        def tell(t):
            I=t.it; k=next(i for i,x in enumerate(I) if x[0] and t.nm(x[0]).endswith('bodyCinfoWithAttachment')); v=t.val(I[k][0],I[k][2]); c=t.val(I[v['shape'][1]][0],I[v['shape'][1]][2]); e=I[c['instances']['elements'][1]]
            hulls=[]
            for j in range(e[3]):
                q=t.val(e[0],e[2]+j*t.sz(e[0])); y=I[q['shape'][1]]; w=t.val(y[0],y[2])['hull']; z=[I[w[g][1]] for g in('vertices','planes','faces','indices','faceLinks','vertexEdges')]
                hulls.append((t.nm(y[0]),q['rotation'],str(q['translation']),[t.b[t.data+i[2]:t.data+i[2]+i[3]*t.sz(i[0])] for i in z]))
            tree=I[c['boundingVolumeData']['simdTree']['nodes'][1]]
            return I[k][3],v,c['aabb'],hulls,t.b[t.data+tree[2]:t.data+tree[2]+tree[3]*t.sz(tree[0])],t.val(I[1][0],I[1][2])['constraintCinfos'][1]
        g,h=tell(s),tell(t)
        if g[2:5]!=h[2:5]: say('frame shape changed')
        if h[0]!=1 or h[5] or h[1]['motionType']!=2 or h[1]['collisionFilterInfo']!=4 or h[1]['mass']!=FRAME_MASS or not h[1]['massDistribution'][1]: say('frame body',h[0],h[1])
        if max(abs(u-v) for u,v in zip(bounds(mesh(FRAMES[r['Mesh']])),bounds(b)))>1e-3: say('frame size')
    else:
        t=Tag(b,b.index(b'TAG0')-4); x=[i for i in t.it if i[0]]; v=t.val(x[3][0],x[3][2]); o=t.val(x[4][0],x[4][2])['obb']; e=list(bounds(b)); C['box']+=1
        for rx,z in TOP:
            if re.fullmatch(rx,r['EditorID']): e[5]=z; C['trimmed']+=1
        g=[o[12+i]-o[3+4*i]-RADIUS for i in range(3)]+[o[12+i]+o[3+4*i]+RADIUS for i in range(3)]
        if max(abs(u-w) for u,w in zip(g,e))>1e-3: say('box size',g,e)
        if v['motionType']!=2 or v['collisionFilterInfo']!=4 or abs(v['mass']-float(r['Body']))>.01 or not 1<=v['mass']<=45: say('body',v['motionType'],v['mass'])
files={str(p.relative_to(OUT)).replace('/','\\') for p in OUT.rglob('*.nif')}
if files!=seen: bad.append(('files',files^seen))
print(len(seen),'meshes',dict(C),'| problems',len(bad),bad[:10])
sys.exit(bool(bad))
