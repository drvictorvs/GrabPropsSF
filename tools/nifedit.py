import struct
class Nif:
    def __init__(s,b):
        s.b=b;i=b.index(b'\n')+1;s.n,s.ver=struct.unpack_from('<II',b,i+9);i+=17
        sh=lambda p:p+1+b[p]
        i=sh(i)+(4 if s.ver>130 else 0);i=sh(sh(i));k=struct.unpack_from('<H',b,i)[0];i+=2;s.kinds=[]
        for _ in range(k): l=struct.unpack_from('<I',b,i)[0];s.kinds.append(b[i+4:i+4+l].decode());i+=4+l
        s.ix=struct.unpack_from('<%dH'%s.n,b,i);i+=2*s.n;s.sizeat=i;s.sizes=list(struct.unpack_from('<%dI'%s.n,b,i));i+=4*s.n
        c=struct.unpack_from('<I',b,i)[0];i+=8;s.strs=[]
        for _ in range(c): l=struct.unpack_from('<I',b,i)[0];s.strs.append(b[i+4:i+4+l].decode('latin1'));i+=4+l
        i+=4+4*struct.unpack_from('<I',b,i)[0];s.off=[]
        for z in s.sizes: s.off.append(i);i+=z
        s.foot=i
    def kind(s,k): return s.kinds[s.ix[k]&0x7fff]
    def find(s,name): return [k for k in range(s.n) if s.kind(k)==name]
    def data(s,k): return s.b[s.off[k]:s.off[k]+s.sizes[k]]
    def str(s,i): return s.strs[i] if 0<=i<len(s.strs) else None
    def replaced(s,k,new):
        b=bytearray(s.b);b[s.off[k]:s.off[k]+s.sizes[k]]=new;struct.pack_into('<I',b,s.sizeat+4*k,len(new));return bytes(b)
