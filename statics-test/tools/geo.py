from lib import *
import phys, math
def parse(b):
    """node transforms and BSGeometry bounds -> model-space AABB"""
    i=b.index(b'\n')+1; ver,end,user,n,bs=struct.unpack_from('<IBIII',b,i); i+=17
    s=lambda i:i+1+b[i]
    i=s(i)
    if bs>130:i+=4
    if bs<131:i=s(i)
    i=s(i);i=s(i)
    k=struct.unpack_from('<H',b,i)[0]; j=i+2; names=[]
    for _ in range(k):
        l=struct.unpack_from('<I',b,j)[0]; names.append(b[j+4:j+4+l].decode()); j+=4+l
    idx=[x&0x7fff for x in struct.unpack_from('<%dH'%n,b,j)]; j+=2*n
    sizes=struct.unpack_from('<%dI'%n,b,j); j+=4*n
    ns,_=struct.unpack_from('<II',b,j); j+=8; strs=[]
    for _ in range(ns):
        l=struct.unpack_from('<I',b,j)[0]; strs.append(b[j+4:j+4+l].decode('latin1')); j+=4+l
    ng=struct.unpack_from('<I',b,j)[0]; j+=4+4*ng
    off=[];
    for z in sizes: off.append(j); j+=z
    av={}
    for x in range(n):
        t=names[idx[x]]
        if t in('NiNode','BSGeometry','BSBlastNode','BSFadeNode'):
            o=off[x]; name,ne=struct.unpack_from('<II',b,o); o+=8+4*ne; ctl,fl=struct.unpack_from('<iI',b,o); o+=8
            T=struct.unpack_from('<3f',b,o); M=struct.unpack_from('<9f',b,o+12); S=struct.unpack_from('<f',b,o+48)[0]; col=struct.unpack_from('<i',b,o+52)[0]; o+=56
            if t=='BSGeometry':
                av[x]=(T,M,S,None,struct.unpack_from('<10f',b,o))
            else:
                nc=struct.unpack_from('<I',b,o)[0]; av[x]=(T,M,S,struct.unpack_from('<%di'%nc,b,o+4),None)
    lo=[1e9]*3;hi=[-1e9]*3
    def ap(P,p):
        for T,M,S in reversed(P): p=[T[r]+S*sum(M[r*3+c]*p[c] for c in range(3)) for r in range(3)]
        return p
    def walk(x,P):
        if x not in av:return
        T,M,S,ch,g=av[x]; P=P+[(T,M,S)]
        if g:
            c,h=g[4:7],g[7:10]
            for q in range(8):
                p=ap(P,[c[a]+(h[a] if q>>a&1 else -h[a]) for a in range(3)])
                for a in range(3): lo[a]=min(lo[a],p[a]);hi[a]=max(hi[a],p[a])
        else:
            for y in ch: walk(y,P)
    walk(0,[]); return lo+hi, strs
def nif(p): return Z.read('meshes/'+p.replace('\\','/'))
if __name__=='__main__':
    err=[]
    for r in OLD:
        a,_=parse(nif(r['Mesh'])); o=struct.unpack('<6f',bytes.fromhex(r['Bounds'])); err.append((max(abs(x-y) for x,y in zip(a,o)),r['EditorID'],[round(x,3) for x in a],[round(x,3) for x in o]))
    err.sort(); print('median',err[len(err)//2][0]); print(*err[-6:],sep='\n')
    for q in ['bonea01','ak_skull','humanbones','agriculture','foundjunk','packagedfood_c','packagedfood_w','portablelight','specimencont','aurora','lightanalyzer','bagfloor','juicemixerparts','robotpart01_t','cart_02','utilitycart03a','cremation','luggybot_set_l','trashbag','merchgen01c','floodlamp','hulk','medsampler']:
        for m in sorted(SCAN['mesh_source']):
            if q in m and 'meshes/'+m.replace('\\','/') in NAMES:
                a,s=parse(nif(m)); print(m.rsplit('\\',1)[1],['%.2f'%(a[i+3]-a[i]) for i in range(3)],[x for x in s if 'geometries' not in x and len(x)<90][:9])
