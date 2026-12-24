#define GP_TEST
#include "../src/GrabPropsSF.cpp"
#include <cassert>
#include <iostream>
#include <set>
using namespace gp;
namespace test {
struct alignas(16) Block {Byte mem[0x380]{};};
struct alignas(16) Large {Byte mem[0x1800]{};};
constexpr size_t n=std::size(entries);
constexpr U prefix=0xfe005000, lodgeID=0x6bb29;
constexpr LONG64 unit=0x80000200001LL;
Large handler;
constexpr size_t extras=std::size(addOns);
Block source,cell,file,ref[n],base[n],item[n],mesh[n],sentinel[6],probe[extras],probeMesh[extras];
U addOnIndex[extras]{}; // 0 = not loaded
Obj handlerPtr=&handler,refs[n],files[6]{nullptr,nullptr,nullptr,nullptr,nullptr,&file};
U depth=0,callbacks=0,releases=0;
Obj getSource(){return &source;}
U addOnID(size_t k,U local){
    return addOns[k].medium?0xfd000000u|(addOnIndex[k]<<16)|local:(addOnIndex[k]<<24)|local;
}
Obj lookup(U id){
    for(size_t k=0;k<extras;++k)if(addOnIndex[k]&&id==addOnID(k,addOns[k].probe))return &probe[k];
    if(id<prefix+0x800||id>=prefix+0x800+n)return nullptr;
    return &item[id-prefix-0x800];
}
void subscribe(Obj s,Obj o){assert(s==&source&&o==&sink);++callbacks;}
void lock(Obj s){assert(s==cell.mem+0x118&&!depth);++depth;}
void unlock(Obj s){assert(s==cell.mem+0x118&&depth==1);--depth;}
std::uint64_t release(Obj form){
    auto* count=reinterpret_cast<volatile LONG64*>(static_cast<Byte*>(form)+8);
    ++releases;
    return static_cast<std::uint64_t>(InterlockedExchangeAdd64(count,-unit)-unit);
}
void setup(){
    g={&handlerPtr,lookup,getSource,&source,&sentinel[0],subscribe,lock,unlock,release,
       &sentinel[1],&sentinel[2],&sentinel[3],&sentinel[4],&sentinel[5]};
    put(&source,0,g.sourceTable);
    put(&handler,0x1590,Array{6,8,files});
    memcpy(file.mem+0x38,"GrabPropsItems.esm",sizeof("GrabPropsItems.esm"));
    put<U8>(&file,0x1b7,0xfe);put<std::uint16_t>(&file,0x21a,5);
    constexpr U lodgeIDs[]={0x1518e4,0x1518d8,0x1518db};
    for(U k=0;k<n;++k){
        auto& e=entries[k];
        refs[k]=&ref[k];
        put(&ref[k],0,g.refTable);put<U8>(&ref[k],0x2e,0x4a);
        put<U>(&ref[k],0x28,k<3?lodgeIDs[k]:0x800000+k);put(&ref[k],0x98,&base[k]);
        put(&base[k],0,g.staticTable); put(&base[k],8,unit*2);put<U>(&base[k],0x28,e.base?e.base:0x07000000u|k);
        put<U8>(&base[k],0x2e,0x2c);put(&base[k],0xe8,g.staticModel);put(&base[k],0xf0,&mesh[k]);
        put(&item[k],0,g.miscTable);put(&item[k],8,unit);
        put(&item[k],0x28,prefix|e.local);put<U8>(&item[k],0x2e,0x28);
        put(&item[k],0xf8,g.miscModel);put(&item[k],0x100,&mesh[k]);
        auto name=std::string("Data/Meshes/")+e.path;
        put<U>(&mesh[k],8,static_cast<U>(name.size()));
        memcpy(mesh[k].mem+0x18,name.c_str(),name.size()+1);
    }
    for(size_t k=0;k<extras;++k){
        put(&probe[k],0,g.staticTable);put(&probe[k],0xe8,g.staticModel);put(&probe[k],0xf0,&probeMesh[k]);
        auto name=std::string("Meshes\\")+addOns[k].path;
        put<U>(&probeMesh[k],8,static_cast<U>(name.size()));
        memcpy(probeMesh[k].mem+0x18,name.c_str(),name.size()+1);
    }
    put<U8>(&cell,0x2e,0x49);put(&cell,0x28,lodgeID);put(&cell,0x80,Array{n,n,refs});
}
// Notify the listener the way the game does, through slot 1 of its table.
void fire(const Event& e,Obj from){
    using Call=U (*)(Obj,const Event*,Obj);
    Call slots[2];
    memcpy(slots,*reinterpret_cast<Obj*>(&sink),sizeof slots);
    assert(slots[1](&sink,&e,from)==0);
}
void addOnChecks(){
    // Any order and index, one add-on missing, then the same IDs under another index.
    for(U shift:{0u,40u}){
        for(size_t k=0;k<extras;++k){
            addOnIndex[k]=k==extras-1?0:static_cast<U>(3+shift+2*k);
            put<U>(&probe[k],0x28,addOnID(k,addOns[k].probe));
        }
        findAddOns();
        size_t held=0;
        for(U key:blockedAddOns){
            const size_t k=(key>>24)-1;
            const U id=addOnID(k,key&0xffffff);
            if(!addOnIndex[k])continue;
            assert(isBlocked(id));++held;
            put(&ref[0],0x28,id);assert(!convert(&ref[0],lodgeID));
            assert(!isBlocked(addOns[k].medium?id+0x10000:id+0x1000000)||shift);
        }
        assert(held>1000&&!isBlocked(addOnID(0,1))&&!isBlocked(0xfe001001));
    }
    put(&probeMesh[0],0x18,char('x'));findAddOns();
    assert(!isBlocked(addOnID(0,blockedAddOns[0]&0xffffff)));
}
void run(){
    std::set<std::string> paths;
    for(auto& e:entries)paths.insert(e.path);
    assert(rules.load("../dist/Data/SFSE/Plugins/GrabPropsSF.ini")&&rules.allow.size()==paths.size());
    for(auto& p:paths)assert(rules.allow.contains(p));
    assert(std::is_sorted(std::begin(blocked),std::end(blocked)));
    assert(std::is_sorted(std::begin(blockedAddOns),std::end(blockedAddOns)));
    rules.debug=false;
    setup();
    Message msg{"SFSE",3,0,nullptr};
    auto event=Event{&cell,0,0};
    fire(event,&source); assert(!swaps.load());
    auto saved=file.mem[0x38];file.mem[0x38]=Byte{0};onMessage(&msg);
    assert(!listening.load());file.mem[0x38]=saved;
    put<std::uint16_t>(&file,0x21a,2);onMessage(&msg);assert(callbacks==0);
    put<std::uint16_t>(&file,0x21a,5);assert(findPrefix(&handler)==prefix);
    msg.type=2;onMessage(&msg);assert(!callbacks);msg.type=3;
    put<U8>(&item[n-1],0x2e,0x2c);onMessage(&msg);assert(!callbacks&&!items[0]);
    put<U8>(&item[n-1],0x2e,0x28);put(&item[4],0x100,&mesh[1]);
    onMessage(&msg);assert(!callbacks);put(&item[4],0x100,&mesh[4]);
    onMessage(&msg);onMessage(&msg);assert(callbacks==1&&listening.load());
    fire(event,&file);assert(!swaps.load());
    for(U stage:{1u,2u,3u,4u})fire(Event{&cell,stage,0},&source);
    assert(!swaps.load()&&!depth);
    rules.excludeCell.insert(lodgeID);fire(event,&source);
    assert(!swaps.load());rules.excludeCell.clear();
    auto test0=[](){return convert(&ref[0],lodgeID);};
    rules.excludeRef.insert(0x1518e4);assert(!test0());rules.excludeRef.clear();
    rules.excludeBase.insert(entries[0].base);assert(!test0());rules.excludeBase.clear();
    rules.deny.insert(entries[0].path);assert(!test0());rules.deny.clear();
    for(U flags:{0x800u,0x20u}){put(&ref[0],0x20,flags);assert(!test0());}
    put<U>(&ref[0],0x20,0);put(&base[0],0x180,&file);assert(!test0());
    put<Obj>(&base[0],0x180,nullptr);put<U8>(&ref[0],0x2e,0x4b);assert(!test0());
    put<U8>(&ref[0],0x2e,0x4a);put(&base[0],0xf0,&mesh[1]);assert(!test0());
    put(&base[0],0xf0,&mesh[0]);put<U>(&ref[0],0x28,0xff007777);assert(!test0());
    for(auto id:blocked){put(&ref[0],0x28,id); assert(!test0());}
    addOnChecks();
    put<U>(&ref[0],0x28,0x1518e4);
    assert(match(0x1518db,0xfe451800,entries[2].path)==&item[2]);
    rules.modBases=false;assert(!match(0x1518db,0xfe451800,entries[2].path));rules.modBases=true;
    assert(!assign(&ref[0],&base[1],&item[1]));
    assert(read<LONG64>(&item[1],8)==unit&&releases==1);
    rules.lodgeOnly=true;fire(event,&source);assert(swaps.load()==3);
    rules.lodgeOnly=false;fire(event,&source);
    assert(swaps.load()==n&&!depth&&releases==n+1);
    fire(event,&source);
    assert(swaps.load()==n&&!depth&&releases==n+1);
    for(size_t i=0;i<n;i++){
        assert(read<Obj>(&ref[i],0x98)==&item[i]);
        assert(read<LONG64>(&base[i],8)==unit&&read<LONG64>(&item[i],8)==unit*2);
        assert(read<U>(&ref[i],0x20)==0);
    }
    std::cout<<"Passed "<<n<<" mappings and "<<std::size(blocked)+std::size(blockedAddOns)<<" protected IDs, add-on lookup at changing indices, missing or mismatched companion, load order, exclusions, type, changed mesh, event phase, repeated cell attach, reference count balance and stale replacement checks.\n";
}
}
int main(){test::run();}
