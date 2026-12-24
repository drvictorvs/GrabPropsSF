"""Build movable box physics from a game template. Only numbers change, never the structure."""
import struct, math
from tag import Tag
def half(x): return struct.pack('<f',x)[2:]                      # hkHalf16: the top half of a float
def packed(v):                                                    # hkPackedVector3
    m=max(abs(x) for x in v); e=math.floor(math.log2(m))-30 if m else -60
    q=[int(round(x/2.0**e/65536)) for x in v]
    if max(map(abs,q))>32767: e+=1; q=[int(round(x/2.0**e/65536)) for x in v]
    return struct.pack('<4h',*q,struct.unpack('<h',struct.pack('<f',2.0**e)[2:])[0])
def box(template,lo,hi,r,mass,material):
    """template: a TAG0 blob; lo/hi: outer box including the radius"""
    b=bytearray(template); t=Tag(bytes(b),0); n={}
    for ty,fl,o,c in t.it:
        if ty: n.setdefault(t.nm(ty),t.data+o)
    names=[t.nm(x[0]) for x in t.it if x[0]]; assert len(names)==15 and names[4]=='hknpBoxShape'
    full=[hi[i]-lo[i] for i in range(3)]; c=[(hi[i]+lo[i])/2 for i in range(3)]; h=[full[i]/2-r for i in range(3)]; assert min(h)>0
    vol=full[0]*full[1]*full[2]
    I=[1.5/12*(full[1]**2+full[2]**2),1.5/12*(full[0]**2+full[2]**2),1.5/12*(full[0]**2+full[1]**2)]   # per kg, with the game's 1.5
    def f(at,*v): struct.pack_into('<%df'%len(v),b,at,*v)
    s=n['hknpBoxShape']; B=t.t[[x[0] for x in t.it if x[0]][4]]
    off={m[0]:m[2] for m in t.allm([x[0] for x in t.it if x[0]][4])}
    f(s+off['convexRadius'],r); struct.pack_into('<Q',b,s+off['userData'],material); b[s+off['maxAllowedPenetration']:s+off['maxAllowedPenetration']+2]=half(.33*min(full)/2)
    f(s+off['obb'],1,0,0,h[0],0,1,0,h[1],0,0,1,h[2],*c,.5)
    x,y,z=[(c[i]-h[i],c[i]+h[i]) for i in range(3)]
    for k in range(8): f(n['hkFloat3']+12*k,x[1-(k&1)],y[1-(k>>1&1)],z[1-(k>>2&1)])
    for k,(nx,d) in enumerate([((1,0,0),-x[1]),((-1,0,0),x[0]),((0,1,0),-y[1]),((0,-1,0),y[0]),((0,0,1),-z[1]),((0,0,-1),z[0])]): f(n['hkVector4']+16*k,*nx,d)
    c0=n['hknpPhysicsSystemData::bodyCinfoWithAttachment']; co={m[0]:m[2] for m in t.allm([x[0] for x in t.it if x[0]][3])}; f(c0+co['mass'],mass)
    d=n['hknpRefMassDistribution']; do=t.allm([x[0] for x in t.it if x[0]][5]); base=[m[2] for m in do if m[0]=='massDistribution'][0]
    f(d+base,*c,vol,0,0,0,1,*I,0)
    p=n['hknpShapeMassProperties']; pt=[x[0] for x in t.it if x[0]][14]; po=[(m[2],m[3]) for m in t.allm(pt) if m[0]=='compressedMassProperties'][0]
    q={m[0]:m[2] for m in t.allm(po[1])}; p+=po[0]; M=vol*1000
    b[p+q['centerOfMass']:p+q['centerOfMass']+8]=packed(c); b[p+q['inertia']:p+q['inertia']+8]=packed([i*M for i in I]); f(p+q['mass'],M); f(p+q['volume'],vol)
    return bytes(b)
