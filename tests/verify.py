"""Read-only verifier for Starfield 1.16.244. Run build.cmd first. Requires pefile.

python tests/verify.py [Starfield.exe versionlib-1-16-244-0.bin]
Without the two paths, only the built files are checked.
"""
from pathlib import Path
from struct import unpack_from
import sys, re, pefile, csv
root = Path(__file__).resolve().parents[1]


def check_game(exe, library):
    game = pefile.PE(exe,fast_load=True)
    lib = Path(library).read_bytes()
    assert unpack_from('<5I',lib)==(5,1,16,244,0)
    assert lib[20:34]==b'Starfield.exe\0'
    assert unpack_from('<3I',lib,84)==(8,0,1274968) and len(lib)==96+4*1274968
    def rva(i):return unpack_from('<I',lib,96+4*i)[0]
    def read(i,offset,size):return game.get_data(rva(i)+offset,size)
    def ref(i,offset,target,opcode):
        prefix=bytes.fromhex(opcode)
        code=read(i,offset,len(prefix)+4)
        assert code.startswith(prefix) and rva(i)+offset+len(code)+unpack_from('<i',code,len(prefix))[0]==rva(target),(i,offset,target)
    def at(i,offset,s):
        expected=bytes.fromhex(s)
        assert read(i,offset,len(expected))==expected,(i,offset)
    bindings=re.findall(r'bind\(x\.(\w+),(\d+),(0x[0-9a-f]+)\)',(root/'src/Install.inl').read_text())
    assert len(bindings)==27
    for name,num,a in bindings:
        assert rva(int(num))==int(a,16) and int(a,16)+32<game.OPTIONAL_HEADER.SizeOfImage,name
    ref(46117,0x71,399392,'488d05')
    ref(46117,0x78,945360,'488905')
    ref(46117,0x20,945360,'488d05')
    for a,i in [(0x6c,46117),(0x8f,123824),(0x1a0,123863),(0x297,35983),(0x31c,46117),(0x33f,123824)]:ref(62768,a,i,'e8')
    at(62768,0x61,'488975974533f64489759f')
    at(62768,0x315,'c7459f01000000')
    at(62768,0x192,'488dbe18010000')
    at(62768,0x1da,'488d8680000000')
    ref(62768,0x71,399336,'488d0d')
    visitor=unpack_from('<Q',read(399336,16,8))[0]-game.OPTIONAL_HEADER.ImageBase
    assert game.get_data(visitor,21)==bytes.fromhex('488b024c8bca4c8b4110488b5108498bc948ff6008')
    assert unpack_from('<Q',read(413258,0x88,8))[0]-game.OPTIONAL_HEADER.ImageBase==rva(63144)
    at(63144,0xc68,'4989bf980000004885ff741048b80100200000080000f0480fc14708')
    ref(63144,0xc95,38742,'e8')
    at(38742,0xac,'48b90000e0fffff7ffff')
    ref(61464,0x141,411780,'488d05')
    ref(61464,0x160,411762,'488d05')
    at(61464,0x167,'488987f8000000')
    at(61464,0x216,'c6472e28')
    ref(59718,0x58,410416,'488d05')
    ref(59718,0x6d,410414,'488d05')
    at(59718,0x74,'488983e8000000')
    at(59718,0xd6,'c6432e2c')
    # The container panel's button data and button press, and what they rely on.
    slots=[a-game.OPTIONAL_HEADER.ImageBase for a in unpack_from('<2Q',read(436935,0x40,16))]
    assert slots==[rva(86556),rva(86557)]
    def leas(i,size):
        code,start=read(i,0,size),rva(i)
        return {start+k+7+unpack_from('<i',code,k+3)[0] for k in range(size-7) if code[k] in (0x48,0x4c) and code[k+1]==0x8d and code[k+2]&0xc7==5}
    assert {rva(411665),rva(411656)}<=leas(61316,0x400)                 # container form
    ref(64118,0x20,838299,'488d05')                                     # inventory change event
    assert unpack_from('<Q',read(838299,0,8))[0]-game.OPTIONAL_HEADER.ImageBase==rva(413803)
    print('Game code: 27 bindings, cell events, form layouts, pointer assignment and the container panel match.')


def check_files():
    p=pefile.PE(str(root/'build/GrabPropsSF.dll'))
    assert p.FILE_HEADER.Machine==0x8664
    exports={a.name:a.address for a in p.DIRECTORY_ENTRY_EXPORT.symbols}
    assert set(exports)=={b'SFSEPlugin_Version',b'SFSEPlugin_Load'}
    info=p.get_data(exports[b'SFSEPlugin_Version'],0x25c)
    version=re.search(r'GP_VERSION "(\d+)\.(\d+)\.(\d+)"',(root/'src/Version.h').read_text()).groups()
    assert info[:8]==b'\1\0\0\0'+bytes([0,*map(int,reversed(version))])
    assert unpack_from('<16I',info,0x210)==(0x01100f40,)+(0,)*15
    assert info[8:].split(b'\0')[0]==b'GrabPropsSF'
    def rows(name): return list(csv.DictReader((root/'data'/name).read_text().splitlines(),delimiter='\t'))
    want={}                                                               # local ID: record type, row, editor ID, mesh, flags
    for r in rows('items.tsv'): want[int(r['LocalID'],16)]=(b'MISC',r,r['EditorID'],r['Mesh'],r['Flags'])
    for r in rows('statics.tsv'):
        mesh='grabpropssf\\'+r['Mesh'].removeprefix('setdressing\\') if r['Body'] else r['Mesh']
        for key,sig,end in (('Item',b'MISC',''),('Container',b'CONT','_Container')):
            if r[key]: want[int(r[key],16)]=(sig,r,r['EditorID']+end,mesh,'02' if r['Materials'] else '')
    assert sorted(want)==list(range(0x800,0x800+len(want))) and max(want)<=0xfff
    m=(root/'build/GrabPropsItems.esm').read_bytes()
    def fields(start,stop):
        while start<stop:
            key,n=unpack_from('<4sH',m,start)
            yield key,m[start+6:start+6+n]
            start+=6+n
        assert start==stop
    sig,sz,flags,id0=unpack_from('<4sIII',m)
    assert (sig,flags,id0)==(b'TES4',0x101,0)
    a=24+sz
    hdr=dict(fields(24,a))
    assert hdr[b'MAST']==b'Starfield.esm\0' and b'ONAM' not in hdr
    assert unpack_from('<II',hdr[b'HEDR'],4)==(len(want)+2,0x1000800+len(want))
    seen=[]
    for group in (b'CONT',b'MISC'):
        sig,sz,label,kind=unpack_from('<4sI4sI',m,a)
        assert (sig,label,kind)==(b'GRUP',group,0)
        end=a+sz
        a+=24
        while a<end:
            sig,sz,flags,id0=unpack_from('<4sIII',m,a)
            assert sig==group and flags==0 and id0>>24==1
            expected,row,editor,mesh,xflg=want[id0&0xffffff]
            seen.append(id0&0xffffff)
            d=dict(fields(a+24,a+24+sz))
            assert expected==group
            assert d[b'MODL']==mesh.encode()+b'\0'
            assert d[b'FULL']==row['Name'].encode()+b'\0'
            assert d[b'EDID']==b'GPSF_'+editor.encode()+b'\0'
            assert d.get(b'MOLM',b'').hex()==row['Materials']
            assert d.get(b'XFLG',b'').hex()==xflg
            assert d[b'OBND'].hex()==row['Bounds'] and any(d[b'OBND'])
            a+=24+sz
        assert a==end
    assert a==len(m) and sorted(seen)==sorted(want)
    data=root/'dist/Data/meshes'
    have={'\\'.join(p.relative_to(data).parts) for p in data.rglob('*') if p.is_file()}
    assert have=={w[3] for w in want.values() if w[3].startswith('grabpropssf\\')},'meshes missing or left over in dist/Data/meshes'
    assert all((data/p.replace('\\','/')).read_bytes()[:20]==b'Gamebryo File Format' for p in have)
    print('Built files: version %s, SFSE exports, %d standalone records and %d meshes match.'%('.'.join(version),len(seen),len(have)))


if len(sys.argv)==3:check_game(*sys.argv[1:])
check_files()
