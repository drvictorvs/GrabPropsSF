import struct
class Tag:
    """Havok tagfile (TAG0) reader: types, items, values"""
    def __init__(s,b,at=0):
        s.b=b;s.at=at;s.sec={}
        s.size=struct.unpack_from('>I',b,at)[0]&0x3fffffff
        s.walk(at,at+s.size)
        d,e=s.sec['DATA'];s.data=d;s.dataend=e
        a,e=s.sec.get('TST1') or s.sec['TSTR'];s.tstr=b[a:e].split(b'\0')
        a,e=s.sec.get('FST1') or s.sec['FSTR'];s.fstr=b[a:e].split(b'\0')
        s.types();s.items()
    def walk(s,i,end):
        while i+8<=end:
            n=struct.unpack_from('>I',s.b,i)[0]; leaf=n>>30&1; n&=0x3fffffff; nm=s.b[i+4:i+8].decode('latin1')
            if n<8: break
            s.sec[nm]=(i+8,i+n)
            if not leaf: s.walk(i+8,i+n)
            i+=n
    def pk(s):
        b=s.b;p=s.p;c=b[p]
        if c<0x80: s.p+=1; return c
        if c<0xc0: s.p+=2; return (c&0x3f)<<8|b[p+1]
        if c<0xe0: s.p+=3; return (c&0x1f)<<16|b[p+1]<<8|b[p+2]
        k=c>>3
        if k==0x1c: s.p+=4; return (c&7)<<24|b[p+1]<<16|b[p+2]<<8|b[p+3]
        if k==0x1d: s.p+=5; return (c&7)<<32|int.from_bytes(b[p+1:p+5],'big')
        if k==0x1e: s.p+=8; return (c&7)<<56|int.from_bytes(b[p+1:p+8],'big')
        s.p+=9; return int.from_bytes(b[p+1:p+9],'big')
    def types(s):
        s.p,e=s.sec.get('TNA1') or s.sec['TNAM']; n=s.pk(); s.t=[None]
        for _ in range(n-1):
            nm=s.tstr[s.pk()].decode();tp=[(s.tstr[s.pk()].decode(),s.pk()) for _ in range(s.pk())]
            s.t.append(dict(name=nm,tpl=tp,parent=0,members=[],size=0,fmt=0,sub=0))
        s.p,e=s.sec.get('TBDY') or s.sec['TBOD']
        while s.p<e:
            i=s.pk()
            if not i: continue
            t=s.t[i];t['parent']=s.pk();f=s.pk()
            if f&1:t['fmt']=s.pk()
            if f&2:t['sub']=s.pk()
            if f&4:t['ver']=s.pk()
            if f&8:t['size']=s.pk();t['al']=s.pk()
            if f&16:t['fl']=s.pk()
            if f&32:
                
                n=s.pk()
                for _ in range(n&0xffff):
                    nm=s.fstr[s.pk()].decode();fl=s.pk()
                    if fl&0x80:s.pk()
                    t['members'].append((nm,fl,s.pk(),s.pk()))
            if f&64:t['ifc']=[(s.pk(),s.pk()) for _ in range(s.pk())]
            if f&128:t['attr']=s.fstr[s.pk()]
    def items(s):
        a,e=s.sec['ITEM'];s.it=[]
        for x,o,n in struct.iter_unpack('<III',s.b[a:e]): s.it.append((x&0xffffff,x>>24,o,n))
    def allm(s,t):
        T=s.t[t];r=s.allm(T['parent']) if T['parent'] else []
        return r+T['members']
    def root(s,t):
        while not s.t[t]['fmt'] and s.t[t]['parent']: t=s.t[t]['parent']
        return t
    def val(s,t,o,depth=0):
        R=s.t[s.root(t)];k=R['fmt']&0x1f;T=s.t[t];b=s.b;o0=s.data+o
        if k==2: return b[o0] if R['fmt']>>13==1 or not s.sz(t)>1 else int.from_bytes(b[o0:o0+s.sz(t)],'little')
        if k==4: z=s.sz(t);return int.from_bytes(b[o0:o0+z],'little',signed=bool(R['fmt']&0x200))
        if k==5: return round(struct.unpack_from('<f',b,o0)[0],5) if s.sz(t)==4 else ('half',b[o0:o0+2].hex())
        if k in(3,6): return ('ptr' if k==6 else 'str',struct.unpack_from('<I',b,o0)[0])
        if k==8:
            n=R['fmt']>>8
            if n: 
                e=R['sub'];return [s.val(e,o+j*s.sz(e),depth+1) for j in range(n)]
            return ('arr',struct.unpack_from('<I',b,o0)[0])
        if k==7: return {m[0]:s.val(m[3],o+m[2],depth+1) for m in s.allm(t)}
        return ('?',R['fmt'],b[o0:o0+s.sz(t)].hex())
    def sz(s,t):
        while not s.t[t]['size'] and s.t[t]['parent']: t=s.t[t]['parent']
        return s.t[t]['size']
    def nm(s,t): 
        T=s.t[t]; return T['name']+('<'+','.join(str(v if a[0]=='v' else s.t[v]['name'] if v<len(s.t) and s.t[v] else v) for a,v in T['tpl'])+'>' if T['tpl'] else '')
