#define GP_TEST
#include "../src/GrabPropsSF.cpp"
#include <cassert>
#include <iostream>
using namespace gp;
struct alignas(16) Block {Byte mem[0x380]{};};
struct alignas(16) Large {Byte mem[0x1800]{};};
constexpr size_t n=std::size(entries); constexpr U prefix=0xfe005000; constexpr LONG64 unit=0x80000200001LL;
Large handler; Block source,cell,file,ref[n],base[n],item[n],from[n],to[n],tag[6];
Obj handlerPtr=&handler,refs[n],files[6]{nullptr,nullptr,nullptr,nullptr,nullptr,&file}; U depth=0,callbacks=0,releases=0;
Obj getSource(){return &source;}
Obj lookup(U id){return id<prefix+0x800||id>=prefix+0x800+n?nullptr:&item[id-prefix-0x800];}
void subscribe(Obj,Obj){++callbacks;} void lockC(Obj s){assert(s==cell.mem+0x118&&!depth);++depth;} void unlockC(Obj){assert(depth==1);--depth;}
std::uint64_t release(Obj f){++releases;return static_cast<std::uint64_t>(InterlockedExchangeAdd64(reinterpret_cast<volatile LONG64*>(static_cast<Byte*>(f)+8),-unit)-unit);}
void str(Block& b,const char* s){put<U>(&b,8,U(strlen(s)));memcpy(b.mem+0x18,s,strlen(s)+1);}
void fire(){using Call=U(*)(Obj,const Event*,Obj);Call s[2];memcpy(s,*reinterpret_cast<Obj*>(&sink),sizeof s);Event e{&cell,0,0};assert(s[1](&sink,&e,&source)==0);}
int main(){
    assert(rules.load("../mod/SFSE/Plugins/GrabStaticsTest.ini")&&rules.allow.size()==n&&rules.lodgeOnly);
    assert(std::is_sorted(std::begin(blocked),std::end(blocked)));
    g={&handlerPtr,lookup,getSource,&source,&tag[0],subscribe,lockC,unlockC,release,&tag[1],&tag[2],&tag[3],&tag[4],&tag[5]};
    put(&source,0,g.sourceTable);put(&handler,0x1590,Array{6,8,files});memcpy(file.mem+0x38,"GrabStaticsTest.esm",20);put<U8>(&file,0x1b7,0xfe);put<std::uint16_t>(&file,0x21a,5);
    for(U k=0;k<n;++k){auto& e=entries[k];refs[k]=&ref[k];
        put(&ref[k],0,g.refTable);put<U8>(&ref[k],0x2e,0x4a);put<U>(&ref[k],0x28,0x900000+k);put(&ref[k],0x98,&base[k]);
        put(&base[k],0,g.staticTable);put(&base[k],8,unit*2);put(&base[k],0x28,e.base);put<U8>(&base[k],0x2e,0x29);put(&base[k],0xe8,g.staticModel);put(&base[k],0xf0,&from[k]);str(from[k],e.path);
        put(&item[k],0,g.miscTable);put(&item[k],8,unit);put(&item[k],0x28,prefix|e.local);put<U8>(&item[k],0x2e,0x28);put(&item[k],0xf8,g.miscModel);put(&item[k],0x100,&to[k]);str(to[k],e.item);}
    put<U8>(&cell,0x2e,0x49);put<U>(&cell,0x28,0x1234);put(&cell,0x80,Array{n,n,refs});
    Message m{"SFSE",3,0,nullptr};onMessage(&m);assert(callbacks==1&&listening.load());
    fire();assert(!swaps.load()); // another cell: Lodge only
    put<U>(&cell,0x28,0x6bb29);
    put<U8>(&base[1],0x2e,0x2c);put<U>(&ref[2],0x28,blocked[0]);str(from[3],"other.nif");put<U>(&ref[4],0x20,0x800);
    fire();assert(swaps.load()==n-4&&!depth);
    put<U8>(&base[1],0x2e,0x29);put<U>(&ref[2],0x28,0x900002);str(from[3],entries[3].path);put<U>(&ref[4],0x20,0);
    fire();fire();assert(swaps.load()==n&&releases==n);
    for(size_t k=0;k<n;++k)assert(read<Obj>(&ref[k],0x98)==&item[k]&&read<LONG64>(&base[k],8)==unit&&read<LONG64>(&item[k],8)==unit*2);
    std::cout<<"Passed "<<n<<" statics\n";
}
