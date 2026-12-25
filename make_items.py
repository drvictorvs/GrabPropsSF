"""Build the small master and matching C++ table. Never renumber a released local ID."""
import csv, re
from pathlib import Path
from struct import pack
root = Path(__file__).resolve().parent
JUNK = 0x65bc
# The terminal and sounds of the game's own plain-mesh containers (SFTER_Loot_Space_MG02_Logs_TerranArmada_01).
TERMINAL = 0x0038D14B
OPEN = bytes.fromhex('d449b519367307fc7a7cd36fef192d96')+bytes(24)
SHUT = bytes.fromhex('0a45e37ed8756cabe1ee7494e10a5d9f')+bytes(24)
def u32(n): return pack('<I',n)
def string(s): return s.encode('ascii')+b'\0'
def sub(key,value): return pack('<4sH',key,len(value))+value
def record(key,form,subs,flags=0):
    content=b''.join(sub(k,v) for k,v in subs)
    return pack('<4sIIIIHH',key,len(content),flags,form,0,0x246,0)+content
def group(key,records): return pack('<4sI4sIII',b'GRUP',sum(map(len,records))+24,key,0,0,0)+b''.join(records)
def rows_of(name): return list(csv.DictReader((root/'data'/name).read_text('ascii').splitlines(),delimiter='\t'))
def own_mesh(row):
    """Mesh of a fixed object's forms: the game's if it can already move, else the copy made by tools/meshes.py."""
    return 'grabpropssf\\'+re.sub(r'^setdressing\\','',row['Mesh']) if row['Body'] else row['Mesh']
def keywords(text): return [int(k,16) for k in text.split(',') if k]
def common(row,editor,mesh,flags):
    bounds=bytes.fromhex(row['Bounds'])
    assert len(bounds)==24 and re.fullmatch(r'[\\a-z0-9_ .-]+\.nif',mesh)
    subs=[(b'EDID',string('GPSF_'+editor)),(b'OBND',bounds),(b'ODTY',u32(0)),(b'FULL',string(row['Name'])),(b'MODL',string(mesh))]
    if row['Materials']:
        mm=bytes.fromhex(row['Materials'])
        assert len(mm)==2+4*int.from_bytes(mm[:2],'little')
        subs.append((b'MOLM',mm))
    subs.append((b'FLLD',u32(1)))
    if flags:subs.append((b'XFLG',flags))
    return subs
def keyword_fields(kw):
    assert all(0<k<0x1000000 for k in kw)
    return [(b'KSIZ',u32(len(kw))),(b'KWDA',b''.join(map(u32,kw)))] if kw else []
def item(row,local,mesh,flags,kw):
    mass=float(row['Mass'])
    assert 0<mass<=15 and JUNK in kw
    return record(b'MISC',0x01000000|local,common(row,row['EditorID'],mesh,flags)+keyword_fields(kw)+[(b'DATA',pack('<if',0,mass))])
def container(row,local,mesh,flags,kw):
    return record(b'CONT',0x01000000|local,common(row,row['EditorID']+'_Container',mesh,flags)+[(b'DATA',b'\0')]+keyword_fields(kw)+
        [(b'NTRM',u32(TERMINAL)),(b'STOP',b''),(b'WED0',OPEN),(b'WED1',SHUT)])
def numbers(values): return ['    '+''.join('0x%08Xu,'%n for n in values[i:i+10]) for i in range(0,len(values),10)]
def exclusions():
    base={int(s,16) for f in ('exclusions.txt','exclusions-statics.txt') for s in (root/'data'/f).read_text('ascii').split()}
    assert not base&{0x1518db,0x1518d8,0x1518e4} and all(0<i<0x1000000 for i in base)
    addons,keys,name=[],set(),None
    for f in ('exclusions-dlc.txt','exclusions-statics-dlc.txt'):
        for line in (root/'data'/f).read_text('ascii').splitlines():
            if line.startswith('#'):
                name,*rest=line.split('\t')[1:]
                if rest:addons.append((name,rest[0]=='medium',int(rest[1],16),rest[2]))
                number=[a[0] for a in addons].index(name)+1
            else:keys.add(number<<24|int(line,16))
    assert 0<len(addons)<255
    return sorted(base),addons,sorted(keys)
def build():
    props,statics=rows_of('items.tsv'),rows_of('statics.tsv')
    assert len(props)==len(set((r['Plugin'],r['BaseID']) for r in props))
    vanilla=[r['BaseID'] for r in props if not r['Plugin']]+[r['BaseID'] for r in statics]
    assert len(vanilla)==len(set(vanilla))
    misc,cont,entries,forms={}, {}, [], []
    for row in props:
        local,base,mesh=int(row['LocalID'],16),int(row['BaseID'],16),row['Mesh']
        assert not row['Plugin'] or sum(r['Mesh']==mesh for r in props)==1
        assert 0<base<0x1000000 and local not in misc
        misc[local]=item(row,local,mesh,bytes.fromhex(row['Flags']),keywords(row['Keywords']))
        entries.append('    {0x%08Xu,0x2C,R"(%s)"},' % (0 if row['Plugin'] else base,mesh))
        forms.append('    {0x%03X,0,0,0,0,R"(%s)"},' % (local,mesh))
    for row in statics:
        local,base,mesh=int(row['Item'],16),int(row['BaseID'],16),own_mesh(row)
        flags,kw=b'\2' if row['Materials'] else b'',keywords(row['Keywords'])
        assert 0<base<0x1000000 and row['Kind'] in ('item','hung','box','cart') and bool(row['Container'])==(row['Kind'] in ('box','cart'))
        assert local not in misc and local not in cont
        misc[local]=item(row,local,mesh,flags,kw+[JUNK])
        box=int(row['Container'] or '0',16)
        if box:
            assert box not in misc and box not in cont
            cont[box]=container(row,box,mesh,flags,kw)
        entries.append('    {0x%08Xu,0x%s,R"(%s)"},' % (base,{'STAT':'29','MSTT':'2C'}[row['Type']],row['Mesh']))
        forms.append('    {0x%03X,0x%03X,1,%d,%d,R"(%s)"},' % (local,box,row['Kind']=='box',row['Kind']=='hung',mesh))
    used=sorted([*misc,*cont])
    assert len(used)==len(misc)+len(cont) and used==list(range(0x800,0x800+len(used))) and used[-1]<=0xfff
    blocked,addons,keys=exclusions()
    table=['// Generated by make_items.py. Row n of entries becomes row n of forms.',
           'constexpr Entry entries[] = {',*entries,'};','constexpr Form forms[] = {',*forms,'};',
           'constexpr U blocked[] = {',*numbers(blocked),'};',
           'constexpr AddOn addOns[] = {',*['    {"%s",%s,0x%06Xu,R"(%s)"},'%(n,str(m).lower(),p,mesh) for n,m,p,mesh in addons],'};',
           '// Add-on number in the top byte, then the local ID.','constexpr U blockedAddOns[] = {',*numbers(keys),'};']
    header=record(b'TES4',0,[
        (b'HEDR',pack('<fII',.96,len(used)+2,0x01000800+len(used))),
        (b'CNAM',string('Grab Props SF')),
        (b'SNAM',string('Items and containers for Grab Props SF. No placed references or cell overrides.')),
        (b'MAST',string('Starfield.esm')),(b'BNAM',string('Main')),(b'INCC',u32(1))],0x101)
    (root/'build').mkdir(exist_ok=True)
    (root/'build/GrabPropsItems.esm').write_bytes(header+group(b'CONT',[cont[k] for k in sorted(cont)])+group(b'MISC',[misc[k] for k in sorted(misc)]))
    (root/'build/Catalog.h').write_text('\n'.join(table)+'\n',encoding='ascii')
    print('Generated %d items and %d containers for %d movable and %d fixed kinds of object, %d excluded references and %d in %d add-ons.'
          %(len(misc),len(cont),len(props),len(statics),len(blocked),len(keys),len(addons)))
if __name__=='__main__':build()
