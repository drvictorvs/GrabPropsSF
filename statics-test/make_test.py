"""Builds the 12-object Lodge test: item master, C++ table and reshaped meshes."""
import sys,struct
sys.path[:0]=['/home/claude/work']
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
byname={txt(d,b'EDID'):f for f,(fl,d) in S.items()}
import lib
don=lib.Z.read('meshes/items/fooddrink_singleitems/all_packaged_consumables/packagedfood_carrot.nif'); i=don.index(b'TAG0')-4
TPL=don[i:i+Tag(don,i).size]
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
items=b''; table=[]; models=[]; bases={}
for loc,(e,name,mass,body) in enumerate(PICK,0x800):
    f=byname[e]; fl,d=S[f]; src=path(d); b=nif(src); out=src; a=struct.unpack('<6f',d[b'OBND'])
    if body is not None:
        nb,a=reshape(b,body); out='grabstaticstest\\'+e.lower()+'.nif'
        q=R/'mod/meshes'/out.replace('\\','/'); q.parent.mkdir(parents=True,exist_ok=True); q.write_bytes(nb)
    kw=[k for k, in struct.iter_unpack('<I',d.get(b'KWDA',b'')) if k!=JUNK]+[JUNK]
    s=[(b'EDID',z('GPST_'+e)),(b'OBND',struct.pack('<6f',*a)),(b'ODTY',b'\0'*4),(b'FULL',z(name)),(b'MODL',z(out))]
    if b'MOLM' in d: s.append((b'MOLM',d[b'MOLM']))
    s.append((b'FLLD',struct.pack('<I',1)))
    if b'MOLM' in d: s.append((b'XFLG',b'\2'))
    s+=[(b'KSIZ',struct.pack('<I',len(kw))),(b'KWDA',struct.pack('<%dI'%len(kw),*kw)),(b'DATA',struct.pack('<if',0,mass))]
    items+=record(b'MISC',0x01000000|loc,s); table.append('    {0x%08Xu,0x%03Xu,R"(%s)",R"(%s)"},'%(f,loc,src,out)); models.append(src); bases[f]=name
grp=struct.pack('<4sI4sIII',b'GRUP',len(items)+24,b'MISC',0,0,0)+items
(R/'mod/GrabStaticsTest.esm').write_bytes(record(b'TES4',0,[(b'HEDR',struct.pack('<fII',.96,len(PICK)+1,0x01000800+len(PICK))),(b'CNAM',z('Grab Props SF')),(b'SNAM',z('Test items for Grab Props SF. No placed references or cell overrides.')),(b'MAST',z('Starfield.esm')),(b'BNAM',z('Main')),(b'INCC',struct.pack('<I',1))],0x101)+grp)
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
s=sorted(skip)
(R/'src/Catalog.h').write_text('// Generated by make_test.py\nconstexpr Entry entries[] = {\n'+'\n'.join(table)+'\n};\nconstexpr U blocked[] = {\n'+'\n'.join('    '+''.join('0x%08Xu,'%n for n in s[i:i+10]) for i in range(0,len(s),10))+'\n};\n')
ini=R/'mod/SFSE/Plugins/GrabStaticsTest.ini'; ini.parent.mkdir(parents=True,exist_ok=True)
ini.write_text('; Grab Statics Test | Steam 1.16.244.0 + GrabStaticsTest.esm\n[Settings]\nEnabled=1\nDebug=1\n; 1 = only the Lodge\nLodgeOnly=1\n\n[Models]\n'+''.join('Model=%s\n'%m for m in models))
print(len(home),'placements',len(skip),'skipped')
lodge=[(x[0],bases[int(x[1],16)],x[3]) for x in L if int(x[1],16) in bases and int(x[0],16) not in skip and not int(x[2],16)&0x820]
c=Counter(x[1] for x in lodge); print('Lodge',len(lodge),dict(c)); json.dump(lodge,open('lodge_test.json','w'))
