"""Build GrabStaticsSF from scans of an installed game: record table, small master, C++ table and meshes.

python make.py            (the scan archives are read from scans/, see tools/source.py)
data/statics.tsv is permanent: rows are only ever added, because their form IDs are in saves.
"""
import sys,csv,struct,re,json,shutil
from pathlib import Path
from collections import Counter
R=Path(__file__).resolve().parent; sys.path.insert(0,str(R/'tools'))
from source import *
from rules import RULES,DONORS,TOP
from mesh import loose,shapes
JUNK=0x65BC; ROLES=set('VMAD XLKR XESP XACT XATR XTEL XPRM XAPD XAPR XEMI XALP XWPK XLKT XPCK XPCS XALG XBPO XLRT XGDS XBSD BFCB'.split())
COLUMNS='BaseID Type EditorID Name Mass Body Kind Item Container Mesh'.split()
RX=[(re.compile(p),n,w,k) for p,n,w,k in RULES]
def rule(e):
    for rx,n,w,k in RX:
        if rx.fullmatch(e): return n or ('Medical Kit' if e[0]=='M' else 'Chemistry Kit'),w,k
def fits(a,cart):
    s=[a[i+3]-a[i] for i in range(3)]
    return max(s)<=2.05 and s[0]*s[1]*s[2]<=1.2 and min(s)>.02
def weigh(a,kg):
    v=1
    for i in range(3): v*=a[i+3]-a[i]
    return round(min(45,max(1,60*v+2*kg)),1)
def select():
    out=[]
    for f,(sig,fl,d) in sorted(BASES.items()):
        e=text(d,b'EDID'); r=rule(e)
        if not r or fl&0x20 or b'VMAD' in d or b'DEST' in d or b'ANAM' in d: continue
        b=mesh(path(d)); a=bounds(b); bodies,mats=shapes(b)
        if not fits(a,r[2]=='cart') or not bodies or not mats: continue
        free=all(x[0]==2 and x[1]==4 for x in bodies)
        if sig=='MSTT' and free: continue                       # GrabPropsSF has these
        out.append(dict(BaseID='%08X'%f,Type=sig,EditorID=e,Name=r[0],Mass='%g'%r[1],Body='' if free else 'game' if path(d) in DONORS else '%g'%weigh(a,r[1]),Kind=r[2],Mesh=path(d)))
    return out
def table():
    p=R/'data/statics.tsv'; old=list(csv.DictReader(p.open(encoding='ascii'),delimiter='\t')) if p.exists() else []
    have={r['BaseID'] for r in old}; used=[int(r[k],16) for r in old for k in('Item','Container') if r[k]]; nxt=max(used,default=0x7ff)+1
    for r in select():
        if r['BaseID'] in have: continue
        r['Item']='%03X'%nxt; nxt+=1; r['Container']=''
        if r['Kind'] in('box','cart'): r['Container']='%03X'%nxt; nxt+=1
        old.append(r)
    assert nxt<=0x1000,nxt
    with p.open('w',encoding='ascii',newline='\n') as h: w=csv.DictWriter(h,COLUMNS,delimiter='\t',lineterminator='\n'); w.writeheader(); w.writerows(old)
    return old
sub=lambda k,v:struct.pack('<4sH',k,len(v))+v; z=lambda s:s.encode('ascii')+b'\0'
def record(key,form,subs,fl=0): c=b''.join(sub(k,v) for k,v in subs); return struct.pack('<4sIIIIHH',key,len(c),fl,form,0,0x246,0)+c
# The game's own plain-mesh containers (SFTER_Loot_Space_MG02_Logs_TerranArmada_01) use this terminal and these sounds.
TERMINAL=0x0038D14B; OPEN=bytes.fromhex('d449b519367307fc7a7cd36fef192d96')+bytes(24); SHUT=bytes.fromhex('0a45e37ed8756cabe1ee7494e10a5d9f')+bytes(24)
def outpath(r): return r['Mesh'] if not r['Body'] else 'grabstaticssf\\'+re.sub(r'^setdressing\\','',r['Mesh'])
def build():
    for f in('build','mod/SFSE/Plugins'): (R/f).mkdir(parents=True,exist_ok=True)
    shutil.copy(R/'GrabStaticsSF.ini',R/'mod/SFSE/Plugins'); shutil.rmtree(R/'mod/meshes',ignore_errors=True)
    rows=table(); items={b'MISC':[],b'CONT':[]}; done={}
    for r in rows:
        f=int(r['BaseID'],16); d=BASES[f][2]; b=mesh(r['Mesh']); a=bounds(b); out=outpath(r)
        for rx,z1 in TOP:
            if re.fullmatch(rx,r['EditorID']): a=a[:5]+type(a)([z1])
        if r['Body'] and out not in done:
            done[out]=loose(b,a,None if r['Body']=='game' else float(r['Body']),TEMPLATE,mesh(DONORS[r['Mesh']]) if r['Body']=='game' else None); q=R/'mod/meshes'/out.replace('\\','/'); q.parent.mkdir(parents=True,exist_ok=True); q.write_bytes(done[out])
        kw=[k for k, in struct.iter_unpack('<I',d.get(b'KWDA',b'')) if k!=JUNK]
        for sig,loc in((b'MISC',r['Item']),(b'CONT',r['Container'])):
            if not loc: continue
            k=kw+[JUNK] if sig==b'MISC' else kw
            s=[(b'EDID',z('GSSF_'+r['EditorID']+('_Container' if sig==b'CONT' else ''))),(b'OBND',struct.pack('<6f',*bounds(b))),(b'ODTY',b'\0'*4),(b'FULL',z(r['Name'])),(b'MODL',z(out))]
            if b'MOLM' in d: s.append((b'MOLM',d[b'MOLM']))
            s.append((b'FLLD',struct.pack('<I',1)))
            if b'MOLM' in d: s.append((b'XFLG',b'\2'))
            k=[(b'KSIZ',struct.pack('<I',len(k))),(b'KWDA',struct.pack('<%dI'%len(k),*k))] if k else []
            if sig==b'MISC': s+=k+[(b'DATA',struct.pack('<if',0,float(r['Mass'])))]
            else: s+=[(b'DATA',b'\0')]+k+[(b'NTRM',struct.pack('<I',TERMINAL)),(b'STOP',b''),(b'WED0',OPEN),(b'WED1',SHUT)]
            items[sig].append(record(sig,0x01000000|int(loc,16),s))
    grp=b''.join(struct.pack('<4sI4sIII',b'GRUP',sum(map(len,items[g]))+24,g,0,0,0)+b''.join(items[g]) for g in(b'CONT',b'MISC'))
    count=sum(map(len,items.values()))
    (R/'mod/GrabStaticsSF.esm').write_bytes(record(b'TES4',0,[(b'HEDR',struct.pack('<fII',.96,count+2,0x01000800+count)),(b'CNAM',z('Grab Props SF')),(b'SNAM',z('Items and containers for Grab Statics SF. No placed references or cell overrides.')),(b'MAST',z('Starfield.esm')),(b'BNAM',z('Main')),(b'INCC',struct.pack('<I',1))],0x101)+grp)
    # placements with a role
    bases={int(r['BaseID'],16) for r in rows}; home={}; skip=set(); dlc={}; total=Counter()
    for plugin,refs in placements():
        main=plugin=='Starfield.esm'; own=len(MASTERS[plugin])
        for ref,base,fl,tags in refs:
            if main:
                if base not in bases: continue
                home[ref]=base; total[base]+=1
                if tags&ROLES or fl&0x400: skip.add(ref)
            elif ref>>24==0:                                     # changes a base-game placement
                if ref in home and (tags&ROLES or fl&0xc20 or base!=home[ref]): skip.add(ref)
            elif plugin in DLC and ref>>24 in(own,0xfd) and (base>>24 or base in bases) and (tags&ROLES or fl&0x400): dlc.setdefault(plugin,set()).add(ref&(0xffff if ref>>24==0xfd else 0xffffff))
    forms=['    {0x%s,%d,%d,%d,R"(%s)"},'%(r['Item'],int(r['Container'],16) if r['Container'] else 0,r['Kind']=='box',r['Kind']=='hung',outpath(r)) for r in rows]
    entries=['    {0x%su,0x%02X,R"(%s)"},'%(r['BaseID'],0x2c if r['Type']=='MSTT' else 0x29,r['Mesh']) for r in rows]
    keys=[i<<24|n for i,p in enumerate(DLC,1) for n in sorted(dlc.get(p,()))]
    lines=lambda v:['    '+''.join('0x%08Xu,'%n for n in v[i:i+10]) for i in range(0,len(v),10)]
    (R/'src/Catalog.h').write_text('\n'.join(['// Generated by make.py. Row n of entries becomes row n of forms.','constexpr Entry entries[] = {']+entries+['};','constexpr Form forms[] = {']+forms+['};','constexpr U blocked[] = {']+lines(sorted(skip))+['};','constexpr AddOn addOns[] = {']+
        ['    {"%s",%s,0x%06Xu,R"(%s)"},'%(p,str(p=='SFBGS003.esm').lower(),*DLC[p]) for p in DLC]+['};','// Add-on number in the top byte, then the local ID.','constexpr U blockedAddOns[] = {']+lines(keys)+['};','']),'ascii')
    json.dump({r['BaseID']:total[int(r['BaseID'],16)] for r in rows},open(R/'build/counts.json','w'))
    print(len(rows),'kinds',Counter(r['Kind'] for r in rows),count,'forms, last ID %X'%(0x7ff+count),len(done),'meshes;',sum(total.values()),'placements,',len(skip),'skipped; add-ons',{p:len(v) for p,v in dlc.items()})
if __name__=='__main__': build()
