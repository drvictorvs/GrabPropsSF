from lib import *
def u32(b,i): return struct.unpack_from('<I',b,i)[0]
def one(b,ix):
    def s(t):
        p=b.index(t,ix); return b[p+4:p-4+(struct.unpack_from('>I',b,p-4)[0]&0xffffff)]
    ds=s(b'DATA'); item=list(struct.iter_unpack('<III',s(b'ITEM')))
    _,off,n=item[u32(ds,56)]
    assert b'mass' in s(b'FST1').split(b'\0')
    return [(u32(ds,i+16)&127,ds[i+40],round(struct.unpack_from('<f',ds,i+112)[0],3)) for i in range(off,off+192*n,192)]
def phys(b):
    out=[];i=0;err=None
    while (i:=b.find(b'TAG0',i))>=0:
        try: out+=one(b,i)
        except Exception as e: err=repr(e)
        i+=4
    return out,err
def blocks(b):
    """block type names from the NIF header"""
    i=b.index(b'\n')+1; ver,end,user,n,bs=struct.unpack_from('<IBIII',b,i); i+=17
    # export strings: author, (bs>=131: u32 unknown), process script, export script, maxfilepath
    def sstr(i): l=b[i]; return i+1+l
    i=sstr(i)
    if bs>130: i+=4
    if bs<131: i=sstr(i)
    i=sstr(i)
    i=sstr(i)
    k=struct.unpack_from('<H',b,i)[0]; j=i+2; names=[]
    for _ in range(k):
        l=u32(b,j); assert l<200; names.append(b[j+4:j+4+l].decode()); j+=4+l
    idx=[x&0x7fff for x in struct.unpack_from('<%dH'%n,b,j)]
    return Counter(names[x] for x in idx)
if __name__=='__main__':
    import pickle
    res={}
    for n in Z.namelist():
        if not n.startswith('meshes/'): continue
        b=Z.read(n); p=n[7:].replace('/','\\')
        ph,err=phys(b)
        try: bl=blocks(b)
        except Exception as e: bl=repr(e)
        res[p]=(ph,err,bl,len(b))
    pickle.dump(res,open('phys.pkl','wb'))
    print(len(res),Counter(type(v[2]).__name__ for v in res.values()),Counter(v[1] for v in res.values()).most_common(5))
    a=[v[2] for v in res.values() if isinstance(v[2],str)][:3];print(a)
    print(Counter(k for v in res.values() if not isinstance(v[2],str) for k in v[2]).most_common(60))
    codex={l.split('\t')[2]:eval(l.rstrip('\n').split('\t')[6]) for l in open('/mnt/user-data/uploads/work/props.tsv')}
    print('codex agreement',sum([(x[0],x[1],round(x[2],2)) for x in res[p][0]]==[tuple(y) for y in v] for p,v in codex.items()),len(codex))
