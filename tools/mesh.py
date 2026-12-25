"""Give a fixed mesh one movable box body, using only structures found in the game's own movable props."""
import struct
from collections import Counter
from nifedit import Nif
from tag import Tag
from box import box
RADIUS=.00866
HEAD='NiNode BSGeometry BSLightingShaderProperty BSEffectShaderProperty NiAlphaProperty'.split()
PLAIN='NiIntegerExtraData NiStringExtraData BSXFlags bhkPhysicsSystem'.split()
def extras(d): return struct.unpack_from('<I',d,4)[0]
def slot(d): return 8+4*extras(d)+60          # collision object of a node
def drop(b,gone):
    """Remove blocks and renumber every reference. Refuses block kinds it does not know."""
    n=Nif(b); keep=[k for k in range(n.n) if k not in gone]; new={-1:-1,**{o:i for i,o in enumerate(keep)}}; out=[]
    def ref(d,o,kinds):
        v=struct.unpack_from('<i',d,o)[0]; assert v==-1 or v in new and n.kind(v) in kinds,(v,v>=0 and n.kind(v),kinds); struct.pack_into('<i',d,o,new[v])
    for k in keep:
        d=bytearray(n.data(k)); t=n.kind(k)
        if t in HEAD:
            e=extras(d)
            for j in range(e): ref(d,8+4*j,PLAIN)
            o=8+4*e; ref(d,o,())
            if t=='NiNode':
                ref(d,o+60,('bhkNPCollisionObject',)); c=struct.unpack_from('<I',d,o+64)[0]
                for j in range(c): ref(d,o+68+4*j,('NiNode','BSGeometry'))
            if t=='BSGeometry':
                ref(d,o+60,()); ref(d,o+104,()); ref(d,o+108,('BSLightingShaderProperty','BSEffectShaderProperty')); ref(d,o+112,('NiAlphaProperty',))
        elif t=='bhkNPCollisionObject': ref(d,0,('NiNode',)); ref(d,6,('bhkPhysicsSystem',))
        else: assert t in PLAIN,t
        out.append(bytes(d))
    at=n.sizeat-2*n.n
    head=b[:at]+struct.pack('<%dH'%len(keep),*[n.ix[k] for k in keep])+struct.pack('<%dI'%len(keep),*map(len,out))+b[n.sizeat+4*n.n:n.off[0]]
    q=head.index(b'\n')+10; assert struct.unpack_from('<I',head,q)[0]==n.n; head=head[:q]+struct.pack('<I',len(keep))+head[q+4:]
    foot=bytearray(b[n.foot:])
    for j in range(struct.unpack_from('<I',foot)[0]): struct.pack_into('<i',foot,4+4*j,new[struct.unpack_from('<i',foot,4+4*j)[0]])
    return head+b''.join(out)+bytes(foot)
def shapes(b):
    """(motion, layer, mass, shape) of each body, and the materials of the shapes"""
    bodies,mats=[],Counter()
    for m in [i for i in range(len(b)) if b.startswith(b'TAG0',i)]:
        t=Tag(b,m-4)
        for ty,fl,o,n in t.it:
            if not ty: continue
            nm=t.nm(ty)
            if nm.endswith('bodyCinfoWithAttachment'):
                for j in range(n): v=t.val(ty,o+j*192); bodies.append((v['motionType'],v['collisionFilterInfo'],v['mass'],t.nm(t.it[v['shape'][1]][0])))
            if nm in('hknpConvexShape','hknpBoxShape','hknpCompressedMeshShape','hknpSphereShape','hknpCapsuleShape','hknpCylinderShape'):
                for j in range(n):
                    u=t.val(ty,o+j*t.sz(ty))['userData'] if n>1 else t.val(ty,o)['userData']
                    if u: mats[u]+=1
    return bodies,mats
def usable(b):
    """One loose body whose shape is given in the root's space"""
    n=Nif(b); c=n.find('bhkNPCollisionObject')
    if [x[:2] for x in shapes(b)[0]]!=[(2,4)] or len(c)!=1: return False
    k=struct.unpack_from('<i',n.data(c[0]))[0]; up={}
    for p in n.find('NiNode'):
        d=n.data(p); o=8+4*extras(d)+64
        for j in range(struct.unpack_from('<I',d,o)[0]): up[struct.unpack_from('<i',d,o+4+4*j)[0]]=p
    while k:
        d=n.data(k)
        if any(abs(x-y)>1e-4 for x,y in zip(struct.unpack_from('<13f',d,8+4*extras(d)+8),(0,0,0,1,0,0,0,1,0,0,0,1,1))): return False
        k=up[k]
    return True
def loose(b,bounds,mass,template,donor=None,body=None):
    """donor: a movable mesh of the same object, whose physics is used as it is. body: a finished physics blob"""
    n=Nif(b); cols=n.find('bhkNPCollisionObject'); phys=n.find('bhkPhysicsSystem'); assert cols and phys
    root=n.data(0); tr=struct.unpack_from('<13f',root,8+4*extras(root)+8)
    assert n.kind(0)=='NiNode' and all(abs(x-y)<1e-4 for x,y in zip(tr,(0,0,0,1,0,0,0,1,0,0,0,1,1))),'root is transformed'
    c=cols[0]
    for k in n.find('NiNode'):
        d=bytearray(Nif(b).data(k)); struct.pack_into('<i',d,slot(d),c if k==0 else -1); b=Nif(b).replaced(k,bytes(d))
    d=bytearray(n.data(c)); assert len(d)==14; struct.pack_into('<iHiI',d,0,0,128,phys[0],0); b=Nif(b).replaced(c,bytes(d))
    if len(cols)>1 or len(phys)>1: b=drop(b,set(cols[1:])|set(phys[1:]))
    n=Nif(b)
    if donor:
        m=Nif(donor); assert usable(donor)
        new=m.data(m.find('bhkPhysicsSystem')[0])
    elif body: new=struct.pack('<I',len(body))+body
    else:
        new=box(template,bounds[:3],bounds[3:],RADIUS,mass,shapes(b)[1].most_common(1)[0][0]); new=struct.pack('<I',len(new))+new
    b=n.replaced(n.find('bhkPhysicsSystem')[0],new)
    n=Nif(b); x,=n.find('BSXFlags'); d=bytearray(n.data(x)); f=struct.unpack_from('<I',d,4)[0]; assert f in(2,10,66,74); struct.pack_into('<I',d,4,66)
    return n.replaced(x,bytes(d))
