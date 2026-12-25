#define GP_TEST
#include "../src/GrabStaticsSF.cpp"
#include <iostream>
#include <vector>
#include <map>
using namespace gp;
#define CHECK(x) do{if(!(x)){std::cout<<"FAILED line "<<__LINE__<<": " #x "\n";return 1;}}while(0)
struct alignas(16) Block {Byte mem[0x380]{};};
struct alignas(16) Large {Byte mem[0x1800]{};};
constexpr U n=kindCount; constexpr U prefix=0xfe005000; constexpr LONG64 unit=0x80000200001LL;
Large handler,player; Block source,changedSource,cell,file,ref[n],base[n],from[n],to[n],tag[12],panel,data,dropped,list,modRef,modBase,probe[4],probeName[4];
std::map<U,Block> made; std::map<U,Obj> world;
Obj handlerPtr=&handler,playerPtr=&player,refs[n+1],files[6]{nullptr,nullptr,nullptr,nullptr,nullptr,&file};
int depth=0,sinks=0,took=0,changes=0,gameTake=0; U panelRow=0; bool pickFails=false,bad=false;
Obj getSource(){return &source;} Obj getChanged(){return &changedSource;}
Obj lookup(U id){auto it=world.find(id);return it==world.end()?nullptr:it->second;}
void subscribe(Obj,Obj){++sinks;}
void lockC(Obj){++depth;} void unlockC(Obj){--depth;}
std::uint64_t release(Obj f){return static_cast<std::uint64_t>(InterlockedExchangeAdd64(reinterpret_cast<volatile LONG64*>(static_cast<Byte*>(f)+8),-unit)-unit);}
Obj* resolve(Obj* out,const U* h){*out=*h==77?&ref[panelRow]:nullptr;if(*out)InterlockedExchangeAdd64(reinterpret_cast<volatile LONG64*>(static_cast<Byte*>(*out)+8),unit);return out;}
bool activate(Obj p,Obj* r){if(p!=&player||read<U8>(read<Obj>(*r,0x98),0x2e)!=0x28)bad=true;++took;if(!pickFails)put<U>(*r,0x20,0x820);return !pickFails;}
bool gameButtons_(Obj,Obj d,signed char i,Obj*){if(i==0){put<U8>(d,0x78,0);put<U8>(d,0xb8,0);}return i<2;}
bool gamePress_(Obj,signed char,bool){++gameTake;return true;}
void addChange(Obj r,U f){if(f!=0x80||r!=&dropped)bad=true;++changes;}
void dirty(Obj,bool){}
Obj refTable[64],valueTable[16],panelTable[16];
void str(Block& b,const char* s){put<U>(&b,8,U(strlen(s)));memset(b.mem+0x18,0,200);memcpy(b.mem+0x18,s,strlen(s)+1);}
template<class S,class E> U send(S& s,E& e,Obj src){using Call=U(*)(Obj,const E*,Obj);Call c[2];memcpy(c,*reinterpret_cast<Obj*>(&s),sizeof c);return c[1](&s,&e,src);}
void fire(){Event e{&cell,0,0};send(sink,e,&source);}
LONG64 count(Obj b){return read<LONG64>(b,8);}
void form(Block& b,U id,U8 type,Block& name,const char* mesh){
    const bool c=type==0x24,m=type==0x28,s=type==0x29; const size_t at=c?0x110:m?0xf8:0xe8;
    put(&b,0,c?g.contTable:m?g.miscTable:s?g.staticTable:g.movableTable);put(&b,8,unit);put(&b,0x28,id);put<U8>(&b,0x2e,type);
    put(&b,at,c?g.contModel:m?g.miscModel:s?g.staticModel:g.movableModel);put(&b,at+8,&name);str(name,mesh);world[id]=&b;}
int main(int argc,char**){
    const bool crates=argc<2; // any argument: Containers=0
    CHECK(rules.load("../GrabStaticsSF.ini")&&rules.enabled&&rules.containers&&!rules.lodgeOnly&&rules.modBases&&rules.modPlacements&&rules.deny.empty());
    rules.containers=crates;
    CHECK(std::is_sorted(std::begin(blocked),std::end(blocked))&&std::is_sorted(std::begin(blockedAddOns),std::end(blockedAddOns)));
    void (*ac)(Obj,U)=&addChange; memcpy(&refTable[0xb8/8],&ac,8); void (*dv)(Obj,bool)=&dirty; memcpy(&valueTable[0x48/8],&dv,8);
    bool (*gb)(Obj,Obj,signed char,Obj*)=&gameButtons_; bool (*gq)(Obj,signed char,bool)=&gamePress_; memcpy(&panelTable[8],&gb,8);memcpy(&panelTable[9],&gq,8);
    g.handler=&handlerPtr;g.lookup=lookup;g.getAttach=getSource;g.source=&source;g.sourceTable=&tag[0];g.registerSink=subscribe;g.lock=lockC;g.unlock=unlockC;g.release=release;
    g.refTable=refTable;g.staticTable=&tag[1];g.staticModel=&tag[2];g.movableTable=&tag[3];g.movableModel=&tag[4];g.miscTable=&tag[5];g.miscModel=&tag[6];g.contTable=&tag[7];g.contModel=&tag[8];
    g.player=&playerPtr;g.resolve=resolve;g.activate=activate;g.getChanged=getChanged;g.changedSource=&changedSource;g.changedTable=&tag[9];g.panelTable=panelTable;g.panelButtons=panelTable[8];g.panelPress=panelTable[9];
    put(&source,0,g.sourceTable);put(&changedSource,0,g.changedTable);put(&handler,0x1590,Array{6,8,files});memcpy(file.mem+0x38,"GrabStaticsSF.esm",18);put<U8>(&file,0x1b7,0xfe);put<std::uint16_t>(&file,0x21a,5);
    U nboxes=0,nmov=0,crate=n,crate2=n,cart=n,bag=n; std::unordered_set<U> ids;
    for(U k=0;k<n;++k){auto& f=forms[k];auto& e=entries[k];
        CHECK(f.item>=0x800&&f.item<0x1000&&ids.insert(f.item).second); form(made[f.item],prefix|f.item,0x28,to[k],f.path);
        if(f.box){CHECK(f.box>=0x800&&f.box<0x1000&&ids.insert(f.box).second);form(made[f.box],prefix|f.box,0x24,to[k],f.path);++nboxes;}
        else CHECK(!f.take);
        if(f.take){if(crate==n)crate=k;else if(crate2==n)crate2=k;}else if(f.box)cart=k;else bag=k;
        nmov+=e.type==0x2c; form(base[k],e.base,e.type,from[k],e.path);put(&base[k],8,unit*2);
        refs[k]=&ref[k];put(&ref[k],0,g.refTable);put<U8>(&ref[k],0x2e,0x4a);put<U>(&ref[k],0x28,0x900000+k);put(&ref[k],0x98,&base[k]);put(&ref[k],0xb0,&cell);}
    CHECK(crate2<n&&cart<n&&bag<n);
    auto boxOf=[&](U k)->Obj{return forms[k].box?&made[forms[k].box]:nullptr;}; auto itemOf=[&](U k)->Obj{return &made[forms[k].item];};
    auto want=[&](U k){return crates&&forms[k].box?boxOf(k):itemOf(k);};
    // add-ons at the load-order places used here
    const U top[4]={0x05,0x07,0x09,0x03};
    for(size_t a=0;a<std::size(addOns);++a)form(probe[a],addOns[a].medium?0xfd000000u|(top[a]<<16)|addOns[a].probe:(top[a]<<24)|addOns[a].probe,0x2c,probeName[a],addOns[a].path);
    put<U8>(&cell,0x2e,0x49);put<U>(&cell,0x28,0x1234);put(&cell,0x80,Array{n,n,refs});
    // a form of the wrong kind stops everything
    put<U8>(boxOf(crate),0x2e,0x28); Message msg{"SFSE",3,0,nullptr};onMessage(&msg);CHECK(!sinks&&!listening.load());put<U8>(boxOf(crate),0x2e,0x24);
    onMessage(&msg);CHECK(sinks==(crates?2:1)&&listening.load()&&(panelTable[8]!=g.panelButtons)==crates&&(panelTable[9]!=g.panelPress)==crates);
    // things that must be left alone
    rules.lodgeOnly=true;fire();CHECK(!swaps.load());rules.lodgeOnly=false;
    rules.excludeCell.insert(0x1234);fire();CHECK(!swaps.load());rules.excludeCell.clear();
    put<U8>(&base[1],0x2e,0x2c);put<U>(&ref[2],0x28,blocked[0]);str(from[3],"other.nif");put<U>(&ref[4],0x20,0x800);rules.deny.insert(entries[5].path);rules.excludeRef.insert(0x900006);rules.excludeBase.insert(entries[7].base);
    U hung=0;rules.hanging=false;for(U k=9;k<n;++k)hung+=forms[k].hung;CHECK(hung);
    U key=blockedAddOns[0],own=(key>>24)-1;put<U>(&ref[8],0x28,(addOns[own].medium?0xfd000000u|(top[own]<<16):top[own]<<24)|(key&0xffffff));
    U left=0;for(U k=0;k<n;++k)left+=k<=8&&k!=0;for(U k=9;k<n;++k)left+=forms[k].hung||!strcmp(entries[k].path,entries[5].path);
    fire();CHECK(swaps.load()==n-left&&!depth);
    put<U8>(&base[1],0x2e,0x29);put<U>(&ref[2],0x28,0x900002);str(from[3],entries[3].path);put<U>(&ref[4],0x20,0);rules.hanging=true;rules.deny.clear();rules.excludeRef.clear();rules.excludeBase.clear();put<U>(&ref[8],0x28,0x900008);
    if(entries[1].type!=0x29)put<U8>(&base[1],0x2e,entries[1].type);
    fire();fire();CHECK(swaps.load()==n);
    for(U k=0;k<n;++k)CHECK(read<Obj>(&ref[k],0x98)==want(k)&&count(&base[k])==unit&&count(want(k))==unit*2);
    // every add-on's exclusions, wherever it loads
    for(U b:blockedAddOns){const U a=(b>>24)-1;const bool m=addOns[a].medium;const U id=(m?0xfd000000u|(top[a]<<16):top[a]<<24)|(b&0xffffff);CHECK(isBlocked(id));CHECK(!isBlocked(m?id^0x00100000:id^0x10000000));}
    // a mod's base with a known mesh, and one with another mesh
    form(modBase,0x0b000123,0x29,probeName[3],entries[bag].path);CHECK(entries[bag].type==0x29);
    put(&modRef,0,g.refTable);put<U8>(&modRef,0x2e,0x4a);put<U>(&modRef,0x28,0x0b000999);put(&modRef,0x98,&modBase);refs[0]=&modRef;put(&cell,0x80,Array{1,n,refs});
    rules.modBases=false;fire();CHECK(swaps.load()==n);rules.modBases=true;rules.modPlacements=false;fire();CHECK(swaps.load()==n);rules.modPlacements=true;fire();CHECK(swaps.load()==n+1&&read<Obj>(&modRef,0x98)==itemOf(U(byMesh.at(entries[bag].path))));
    if(!crates){std::cout<<"Passed "<<n<<" objects as items only\n";return 0;}
    // the container panel
    Buttons buttons;Press press;memcpy(&buttons,&panelTable[8],8);memcpy(&press,&panelTable[9],8);
    for(size_t at:{0x60,0x80,0xa0,0xc0})put(&data,at,Obj(valueTable));
    auto enabled=[&](signed char i=0){bool r=buttons(&panel,&data,i,nullptr);return r&&read<U8>(&data,0x78)&&read<U8>(&data,0xb8);};
    put<U>(&panel,0x48,76);CHECK(!enabled());                  // nothing in view
    put<U>(&panel,0x48,77);panelRow=crate;CHECK(enabled());    // empty crate
    put<U8>(&data,0x78,0);CHECK(!enabled(1));
    panelRow=cart;CHECK(!enabled());panelRow=bag;CHECK(!enabled()); // a cart is never an item
    panelRow=crate;Block entry[2];put(&ref[crate],0xa0,&list);put(&list,0x28,Array{1,1,reinterpret_cast<Obj*>(&entry[0])});put<U>(&entry[0],0x10,3);
    CHECK(!enabled());press(&panel,0,false);CHECK(gameTake==1&&!took); // something inside: the game takes that
    put<U>(&entry[0],0x10,0);CHECK(enabled());
    put<U>(&player,0xf54,3);CHECK(!enabled());press(&panel,0,false);CHECK(gameTake==2&&!took);put<U>(&player,0xf54,0); // while dragging
    press(&panel,1,false);CHECK(gameTake==3&&!took);           // Transfer is untouched
    pickFails=true;CHECK(press(&panel,0,false)&&took==1&&read<Obj>(&ref[crate],0x98)==itemOf(crate));pickFails=false; // stays usable as an item
    panelRow=crate2;CHECK(press(&panel,0,false)&&took==2&&!bad);
    CHECK(count(boxOf(crate))==unit&&count(itemOf(crate))==unit*2&&count(&ref[crate])==0&&!depth);
    // dropping it
    put(&dropped,0,g.refTable);put<U8>(&dropped,0x2e,0x4a);put<U>(&dropped,0x28,0xff000123);put(&dropped,0x98,itemOf(crate));world[0xff000123]=&dropped;
    Changed e{0x14,0,prefix|forms[crate].item,2,0xff000123};send(changedSink,e,&changedSource);CHECK(!changes&&read<Obj>(&dropped,0x98)==itemOf(crate)); // a stack
    e.count=1;e.to=0x55;send(changedSink,e,&changedSource);CHECK(!changes);                // given to a container
    e.to=0;e.base=prefix|forms[bag].item;send(changedSink,e,&changedSource);CHECK(!changes); // some other item
    e.base=prefix|forms[crate].item;send(changedSink,e,&changedSource);CHECK(changes==1&&read<Obj>(&dropped,0x98)==boxOf(crate)&&!bad);
    send(changedSink,e,&changedSource);CHECK(changes==1);
    std::cout<<"Passed "<<n<<" objects ("<<nmov<<" movable statics, "<<hung<<" hanging), "<<nboxes<<" containers, "<<std::size(blocked)<<" + "<<std::size(blockedAddOns)<<" exclusions\n";
}
