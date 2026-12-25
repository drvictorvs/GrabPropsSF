import sys; sys.path[:0]=['/home/claude/work']
from s3 import *
import geo,glob
for p in sorted(glob.glob('/home/claude/st/mod/meshes/grabstaticstest/*.nif')):
    if 'utilitycart' in p: continue
    b=open(p,'rb').read(); n=Nif(b); t=Tag(b,b.index(b'TAG0')-4); x=[i for i in t.it if i[0]]
    c=t.val(x[3][0],x[3][2]); q=t.val(x[4][0],x[4][2]); a,_=geo.parse(b); o=q['obb']
    bx=[o[12+i]-o[3+4*i]-.00866 for i in range(3)]+[o[12+i]+o[3+4*i]+.00866 for i in range(3)]
    k=n.find('bhkNPCollisionObject')[0]; root=n.data(0); ro=struct.unpack_from('<i',root,8+4*struct.unpack_from('<I',root,4)[0]+60)[0]
    others=[z for z in n.find('NiNode')[1:] if struct.unpack_from('<i',n.data(z),8+4*struct.unpack_from('<I',n.data(z),4)[0]+60)[0]!=-1]
    ok=dict(end=len(b)-n.foot,motion=c['motionType'],layer=c['collisionFilterInfo'],mass=c['mass'],box=all(abs(u-v)<1e-3 for u,v in zip(bx,a)),bsx=[struct.unpack_from('<iI',n.data(k))[1] for k in n.find('BSXFlags')],col=struct.unpack_from('<iHiI',n.data(k)),root=ro==k,others=others,phys=[struct.unpack_from('<I',n.data(k))[0]+4==n.sizes[k] for k in n.find('bhkPhysicsSystem')])
    print(p.split('/')[-1],'%.2fx%.2fx%.2f'%tuple(a[i+3]-a[i] for i in range(3)),ok)

# The cart: one combined body from the game's movable cart, five drawer bodies removed.
import lib,hashlib
def tree(b):
    n=Nif(b); out=[]
    def go(k,path,d=0):
        x=n.data(k); e=struct.unpack_from('<I',x,4)[0]; o=8+4*e; nm=n.str(struct.unpack_from('<i',x)[0]); col=struct.unpack_from('<i',x,o+60)[0]
        ex=[n.kind(struct.unpack_from('<i',x,8+4*j)[0]) for j in range(e)]
        if n.kind(k)=='BSGeometry':
            sh=struct.unpack_from('<i',x,o+108)[0]; assert n.kind(sh)=='BSLightingShaderProperty'
            y=n.data(sh); m=n.str(struct.unpack_from('<i',y)[0]); out.append((path,nm,m,ex,x[o+8:o+60],hashlib.md5(x[o+116:]).hexdigest())); return
        out.append((path,nm,None,ex,x[o+8:o+60],None)); c=struct.unpack_from('<I',x,o+64)[0]
        for j in range(c): go(struct.unpack_from('<i',x,o+68+4*j)[0],path+'/'+nm)
        cols.append(col)
    cols=[]; go(0,''); return n,out,cols
a=lib.Z.read('meshes/setdressing/interactivehavok/ih_utilitycart03a.nif'); b=open('mod/meshes/grabstaticstest/ih_utilitycart03a.nif','rb').read()
na,ta,ca=tree(a); nb,tb,cb=tree(b); don=Nif(lib.Z.read('meshes/setdressing/dlc001/oracle/floatingobjects/sfbgs001_utilitycart03a.nif'))
print('cart: blocks',na.n,'->',nb.n,'| same parts, names, materials and positions',ta==tb,'| root collision',[c for c in cb if c!=-1]==nb.find('bhkNPCollisionObject'),
 '| end',len(b)-nb.foot==len(a)-na.foot,'| body = donor',nb.data(nb.find('bhkPhysicsSystem')[0])==don.data(don.find('bhkPhysicsSystem')[0]),'| bsx',[struct.unpack_from('<iI',nb.data(k))[1] for k in nb.find('BSXFlags')],'| kinds',dict(Counter(nb.kind(k) for k in range(nb.n))),
 '| collision',struct.unpack_from('<iHiI',nb.data(nb.find('bhkNPCollisionObject')[0])),nb.find('bhkPhysicsSystem'),'| footer',struct.unpack_from('<Ii',b,nb.foot),struct.unpack_from('<Ii',a,na.foot))
