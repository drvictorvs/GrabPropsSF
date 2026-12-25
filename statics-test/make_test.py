"""Builds the Lodge test: items and containers, C++ table and reshaped meshes."""
import sys,struct
sys.path[:0]=['/home/claude/work']
import re
from s3 import *
from box import box
import geo
from pathlib import Path
R=Path('/home/claude/st'); JUNK=0x65BC
ROLES=set('VMAD XLKR XESP XACT XATR XTEL XPRM XAPD XAPR XEMI XALP XWPK XLKT XPCK XPCS XALG XBPO XLRT XGDS XBSD BFCB'.split())
# editor ID, item name, inventory mass, body mass (None: the mesh can already move)
PICK=[('CardboardBox01','Cardboard Box',1,5),('StorageBinA_02','Storage Bin',1,10),('LampTable01','Table Lamp',2,5),('PictureFrame_Fancy_01','Framed Picture',3,10),
('Plant_Succulent_LG02','Potted Succulent',1,5),('StackOfPaperWork01','Stack of Paperwork',.5,5),('CandleGen_D02','Candle',.2,1),('BathTowels01','Folded Towels',.5,2),
('ModelShipBeagle01','Model Ship',1,3),('FireExtinguisherBase01','Fire Extinguisher',1.6,5),('LampDeskGen02_On','Desk Lamp',1,None),('BookStack03','Stack of Books',1.5,None)]
import lib
for f,(fl,d,_) in lib.MSTT.items(): S.setdefault(f,(fl,d))
byname={txt(d,b'EDID'):f for f,(fl,d) in S.items()}
# test 2: (editor ID, name, mass as an item or None, body mass, container?)
PICK2=[('AK_Bag_Produce02_Close_Alt01','Produce Bag',2,8,False),('Crate_WaterBrick01','Water Container',4,10,False),
('Crate_MerchGen01C_Nobrand','Merchandise Crate',5,30,True),('CrateGeneric_Cloth_A01','Covered Crate',3,12,True),('CrateGeneric_A03','Storage Crate',3,12,True),
('IH_UtilityCart03A','Utility Cart',None,15,True),('Crate_MerchGen01C','Folding Crate',5,30,True)]
don=lib.Z.read('meshes/items/fooddrink_singleitems/all_packaged_consumables/packagedfood_carrot.nif'); i=don.index(b'TAG0')-4
TPL=don[i:i+Tag(don,i).size]
def mesh(p):
    q='meshes/'+p.replace('\\','/')
    return W.read(q) if q in W.namelist() else lib.Z.read(q)
def drop(b,gone):
    """Remove blocks and renumber every reference. Knows the block kinds in the cart and refuses others."""
    n=Nif(b); keep=[k for k in range(n.n) if k not in gone]; new={-1:-1,**{o:i for i,o in enumerate(keep)}}; out=[]
    def ref(d,o,kinds):
        v=struct.unpack_from('<i',d,o)[0]; assert v==-1 or v in new and n.kind(v) in kinds,(v,kinds); struct.pack_into('<i',d,o,new[v])
    for k in keep:
        d=bytearray(n.data(k)); t=n.kind(k)
        if t in('NiNode','BSGeometry','BSLightingShaderProperty'):
            e=struct.unpack_from('<I',d,4)[0]
            for j in range(e): ref(d,8+4*j,('NiIntegerExtraData','BSXFlags'))
            o=8+4*e; ref(d,o,())
            if t=='NiNode':
                ref(d,o+60,('bhkNPCollisionObject',)); c=struct.unpack_from('<I',d,o+64)[0]
                for j in range(c): ref(d,o+68+4*j,('NiNode','BSGeometry'))
            if t=='BSGeometry':
                ref(d,o+60,()); ref(d,o+104,()); ref(d,o+108,('BSLightingShaderProperty',)); ref(d,o+112,())
        elif t=='bhkNPCollisionObject': ref(d,0,('NiNode',)); ref(d,6,('bhkPhysicsSystem',))
        else: assert t in('NiIntegerExtraData','BSXFlags','bhkPhysicsSystem'),t
        out.append(bytes(d))
    h=bytearray(b[:n.off[0]]); at=n.sizeat-2*n.n
    head=bytes(h[:at])+struct.pack('<%dH'%len(keep),*[n.ix[k] for k in keep])+struct.pack('<%dI'%len(keep),*map(len,out))+bytes(h[n.sizeat+4*n.n:])
    q=head.index(b'\n')+1+9; assert struct.unpack_from('<I',head,q)[0]==n.n; head=head[:q]+struct.pack('<I',len(keep))+head[q+4:]
    foot=bytearray(b[n.foot:]); r=struct.unpack_from('<I',foot)[0]
    for j in range(r): struct.pack_into('<i',foot,4+4*j,new[struct.unpack_from('<i',foot,4+4*j)[0]])
    return head+b''.join(out)+bytes(foot)
def onebody(b,donor,mass):
    """One movable body for the whole object, taken from the game's own movable version of it."""
    n=Nif(b); m=Nif(donor); src=m.data(m.find('bhkPhysicsSystem')[0]); cols=n.find('bhkNPCollisionObject'); at=lambda k:8+4*struct.unpack_from('<I',n.data(k),4)[0]+60
    assert struct.unpack_from('<i',n.data(0),at(0))[0]==cols[0]
    for k in n.find('NiNode')[1:]:
        d=bytearray(Nif(b).data(k)); struct.pack_into('<i',d,at(k),-1); b=Nif(b).replaced(k,bytes(d))
    b=drop(b,set(cols[1:])); n=Nif(b); b=n.replaced(n.find('bhkPhysicsSystem')[0],src); n=Nif(b)
    x=n.find('BSXFlags')[0]; d=bytearray(n.data(x)); assert struct.unpack_from('<I',d,4)[0]==74; struct.pack_into('<I',d,4,66)
    a,_=geo.parse(b); w,_=geo.parse(donor); assert all(abs(x-y)<.02 for x,y in zip(a,w)),(a,w)
    return n.replaced(x,bytes(d)),a
def material(b):
    c=Counter()
    for m in [i for i in range(len(b)) if b.startswith(b'TAG0',i)]:
        t=Tag(b,m-4)
        for ty,fl,o,n in t.it:
            if ty and t.nm(ty) in('hknpConvexShape','hknpBoxShape','hknpCompressedMeshShape','hknpSphereShape','hknpCapsuleShape'):
                u=t.val(ty,o)['userData']
                if u: c[u]+=1
    return c.most_common(1)[0][0]
def reshape(b,mass):
    n=Nif(b); c=n.find('bhkNPCollisionObject'); assert len(c)==1
    c=c[0]; target,flags,ref,body=struct.unpack_from('<iHiI',n.data(c)); assert body==0
    # The body drives the root, as in the game's own movable props.
    slot=lambda k:8+4*struct.unpack_from('<I',n.data(k),4)[0]+8+52
    root=n.data(0); o=8+4*struct.unpack_from('<I',root,4)[0]+8; tr=struct.unpack_from('<13f',root,o)
    assert all(abs(x-y)<1e-4 for x,y in zip(tr,(0,0,0,1,0,0,0,1,0,0,0,1,1)))
    if target:
        d=bytearray(n.data(target)); assert struct.unpack_from('<i',d,slot(target))[0]==c and struct.unpack_from('<i',root,slot(0))[0]==-1
        struct.pack_into('<i',d,slot(target),-1); b=n.replaced(target,bytes(d))
        d=bytearray(root); struct.pack_into('<i',d,slot(0),c); b=Nif(b).replaced(0,bytes(d))
        d=bytearray(n.data(c)); struct.pack_into('<i',d,0,0); b=Nif(b).replaced(c,bytes(d)); n=Nif(b)
    a,_=geo.parse(b); new=box(TPL,a[:3],a[3:],.00866,mass,material(b))
    k=ref; assert n.kind(k)=='bhkPhysicsSystem'; b=n.replaced(k,struct.pack('<I',len(new))+new)
    n=Nif(b); x=n.find('BSXFlags')[0]; d=bytearray(n.data(x)); assert struct.unpack_from('<I',d,4)[0] in(2,10,66,74); struct.pack_into('<I',d,4,66); return n.replaced(x,bytes(d)),a
sub=lambda k,v:struct.pack('<4sH',k,len(v))+v; z=lambda s:s.encode('ascii')+b'\0'
def record(key,form,subs,fl=0): c=b''.join(sub(k,v) for k,v in subs); return struct.pack('<4sIIIIHH',key,len(c),fl,form,0,0x246,0)+c
items={b'MISC':b'',b'CONT':b''}; forms=[]; table=[]; pairs=[]; models=[]; bases={}; made={}
def shape(e,f,body):
    """mesh path to use, bounds"""
    if e in made: return made[e]
    fl,d=S[f]; src=path(d); b=mesh(src); out=src; a=struct.unpack('<6f',d[b'OBND'])
    if body is not None:
        nb,a=onebody(b,lib.Z.read('meshes/setdressing/dlc001/oracle/floatingobjects/sfbgs001_utilitycart03a.nif'),body) if e=='IH_UtilityCart03A' else reshape(b,body)
        out='grabstaticstest\\'+e.lower()+'.nif'; q=R/'mod/meshes'/out.replace('\\','/'); q.parent.mkdir(parents=True,exist_ok=True); q.write_bytes(nb)
    made[e]=(src,out,a); return made[e]
# The game's own plain-mesh containers (SFTER_Loot_Space_MG02_Logs_TerranArmada_01) use this terminal and these sounds.
OPEN=bytes.fromhex('d449b519367307fc7a7cd36fef192d96')+bytes(24); SHUT=bytes.fromhex('0a45e37ed8756cabe1ee7494e10a5d9f')+bytes(24)
def add(sig,e,name,body,mass=None):
    f=byname[e]; fl,d=S[f]; src,out,a=shape(e,f,body); loc=0x800+len(forms)
    kw=[k for k, in struct.iter_unpack('<I',d.get(b'KWDA',b'')) if k!=JUNK]+([JUNK] if sig==b'MISC' else [])
    s=[(b'EDID',z('GPST_'+e+('_Container' if sig==b'CONT' else ''))),(b'OBND',struct.pack('<6f',*a)),(b'ODTY',b'\0'*4),(b'FULL',z(name)),(b'MODL',z(out))]
    if b'MOLM' in d: s.append((b'MOLM',d[b'MOLM']))
    s.append((b'FLLD',struct.pack('<I',1)))
    if b'MOLM' in d: s.append((b'XFLG',b'\2'))
    k=[(b'KSIZ',struct.pack('<I',len(kw))),(b'KWDA',struct.pack('<%dI'%len(kw),*kw))] if kw else []
    if sig==b'MISC': s+=k+[(b'DATA',struct.pack('<if',0,mass))]
    else: s+=[(b'DATA',b'\0')]+k+[(b'NTRM',struct.pack('<I',0x0038D14B)),(b'STOP',b''),(b'WED0',OPEN),(b'WED1',SHUT)]
    items[sig]+=record(sig,0x01000000|loc,s); forms.append('    {0x%03Xu,0x%02X,R"(%s)"},'%(loc,0x28 if sig==b'MISC' else 0x24,out))
    return len(forms)-1
def use(e,name,k):
    f=byname[e]; src=made[e][0]; kind=0x2c if f in lib.MSTT else 0x29
    table.append('    {0x%08Xu,0x%02X,%d,R"(%s)"},'%(f,kind,k,src)); models.append(src); bases[f]=name
for e,name,mass,body in PICK: k=add(b'MISC',e,name,body,mass); use(e,name,k)
for e,name,mass,body,box_ in PICK2:
    if not box_: k=add(b'MISC',e,name,body,mass); use(e,name,k); continue
    k=add(b'CONT',e,name,body); use(e,name,k)
    if mass is not None: pairs.append('    {%d,%d},'%(k,add(b'MISC',e,name,body,mass)))
grp=b''.join(struct.pack('<4sI4sIII',b'GRUP',len(items[g])+24,g,0,0,0)+items[g] for g in(b'CONT',b'MISC'))
(R/'mod/GrabStaticsTest.esm').write_bytes(record(b'TES4',0,[(b'HEDR',struct.pack('<fII',.96,len(forms)+2,0x01000800+len(forms))),(b'CNAM',z('Grab Props SF')),(b'SNAM',z('Test items for Grab Props SF. No placed references or cell overrides.')),(b'MAST',z('Starfield.esm')),(b'BNAM',z('Main')),(b'INCC',struct.pack('<I',1))],0x101)+grp)
skip=set(); home={}
meta=json.loads(W.read('scan.json'))
for q in meta['plugins']:
    p=q['plugin']
    if f'placed/{p}.tsv' not in W.namelist(): continue
    m=json.loads(W.read(f'placed/{p}.json')); tags=[set(t.split()) for t in m['tags']]; order=[x.lower() for x in m['masters']]
    for l in W.read(f'placed/{p}.tsv').decode().splitlines():
        if not l: continue
        r,ba,fl,c,n=l.split('\t'); r,ba,fl,n=int(r,16),int(ba,16),int(fl,16),int(n)
        main=p=='Starfield.esm'
        if main and ba in bases: home[r]=ba
        elif not main and not (r>>24==0 and order and order[0]=='starfield.esm' and r in home): continue
        elif main: continue
        if tags[n]&ROLES or fl&(0x400 if main else 0xc20) or ba!=home[r]: skip.add(r)
for p in [q.split('/')[1][:-4] for q in lib.Z.namelist() if q.startswith('placed/') and q.endswith('.tsv')]:
    order=[x.lower() for x in lib.masters(p)]; main=p=='Starfield.esm'
    for r,ba,fl,c,t in lib.placed(p):
        if ba not in lib.MSTT or ba not in bases:
            if main or r not in home or home[r] not in lib.MSTT or not(order and order[0]=='starfield.esm'): continue
        if main: home[r]=ba
        elif r not in home or not(order and order[0]=='starfield.esm'): continue
        if set(t)&ROLES or fl&(0x400 if main else 0xc20) or ba!=home[r]: skip.add(r)
s=sorted(skip)
(R/'src/Catalog.h').write_text('// Generated by make_test.py\nconstexpr Form forms[] = {\n'+'\n'.join(forms)+'\n};\nconstexpr Pair pairs[] = {\n'+'\n'.join(pairs)+'\n};\nconstexpr Entry entries[] = {\n'+'\n'.join(table)+'\n};\nconstexpr U blocked[] = {\n'+'\n'.join('    '+''.join('0x%08Xu,'%n for n in s[i:i+10]) for i in range(0,len(s),10))+'\n};\n')
ini=R/'mod/SFSE/Plugins/GrabStaticsTest.ini'; ini.parent.mkdir(parents=True,exist_ok=True)
ini.write_text('; Grab Statics Test | Steam 1.16.244.0 + GrabStaticsTest.esm\n[Settings]\nEnabled=1\nDebug=1\n; 1 = only the Lodge\nLodgeOnly=1\n\n[Models]\n'+''.join('Model=%s\n'%m for m in models))
print(len(home),'placements',len(skip),'skipped')
lodge=[(x[0],bases[int(x[1],16)],x[3]) for x in L if int(x[1],16) in bases and int(x[0],16) not in skip and not int(x[2],16)&0x820]
c=Counter(x[1] for x in lodge); print('Lodge',len(lodge),dict(c)); json.dump(lodge,open('lodge_test.json','w'))
