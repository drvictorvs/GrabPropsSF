// A simulated game: every kind of object, the events, the container panel and the exclusions.
// Any argument runs the same objects with Containers=0.
#define GP_TEST
#include "../src/GrabPropsSF.cpp"
#include <iostream>
#include <map>
#include <memory>
#include <set>
using namespace gp;
#define CHECK(x) do{if(!(x)){std::cout<<"FAILED line "<<__LINE__<<": " #x "\n";return 1;}}while(0)
struct alignas(16) Block {Byte mem[0x380]{};};
struct alignas(16) Large {Byte mem[0x1800]{};};
constexpr U n=kindCount, prefix=0xfe005000, extras=U(std::size(addOns));
constexpr LONG64 unit=0x80000200001LL;
Large handler,player;
Block source,changedSource,cell,file,ref[n],base[n],from[n],to[n],tag[12],panel,data,dropped,list,modRef,modBase,modMesh,probe[extras],probeMesh[extras];
std::map<U,std::unique_ptr<Block>> made;
std::map<U,Obj> world;
Obj handlerPtr=&handler,playerPtr=&player,refs[n],files[6]{nullptr,nullptr,nullptr,nullptr,nullptr,&file};
int depth=0,sinks=0,took=0,changes=0,gameTake=0;
U panelRow=0,addOnIndex[extras]{};
bool pickFails=false,bad=false,noMeshes=false;
Obj getSource(){return &source;}
Obj getChanged(){return &changedSource;}
Obj lookup(U id){auto it=world.find(id);return it==world.end()?nullptr:it->second;}
void subscribe(Obj,Obj){++sinks;}
void lockCell(Obj){++depth;}
void unlockCell(Obj){--depth;}
void retain(Obj f){InterlockedExchangeAdd64(reinterpret_cast<volatile LONG64*>(static_cast<Byte*>(f)+8),unit);}
std::uint64_t release(Obj f){return static_cast<std::uint64_t>(InterlockedExchangeAdd64(reinterpret_cast<volatile LONG64*>(static_cast<Byte*>(f)+8),-unit)-unit);}
Obj* resolve(Obj* out,const U* handle){*out=*handle==77?&ref[panelRow]:nullptr;if(*out)retain(*out);return out;}
bool activate(Obj p,Obj* r){
    if(p!=&player||read<U8>(read<Obj>(*r,0x98),0x2e)!=0x28)bad=true;
    ++took;
    if(!pickFails)put<U>(*r,0x20,0x820);
    return !pickFails;
}
bool panelButtons(Obj,Obj d,signed char i,Obj*){if(i==0){put<U8>(d,0x78,0);put<U8>(d,0xb8,0);}return i<2;}
bool panelPress(Obj,signed char,bool){++gameTake;return true;}
void addChange(Obj r,U flag){if(flag!=0x80||r!=&dropped)bad=true;++changes;}
void dirty(Obj,bool){}
bool meshes(const char* path){return !noMeshes&&!strncmp(path,"grabpropssf\\",12);}
Obj refTable[64],valueTable[16],panelTable[16];
template<class F> void slot(Obj* table,size_t at,F f){memcpy(reinterpret_cast<Byte*>(table)+at,&f,sizeof f);}
void name(Block& b,const char* s){
    auto text=std::string("Data/Meshes/")+s;
    put<U>(&b,8,static_cast<U>(text.size()));
    memset(b.mem+0x18,0,0x200);memcpy(b.mem+0x18,text.c_str(),text.size()+1);
}
void form(Block& b,U id,U8 type,Block& mesh,const char* path){
    const bool cont=type==0x24,misc=type==0x28,fixed=type==0x29;
    const size_t at=cont?0x110:misc?0xf8:0xe8;
    put(&b,0,cont?g.contTable:misc?g.miscTable:fixed?g.staticTable:g.movableTable);
    put(&b,8,unit);put(&b,0x28,id);put<U8>(&b,0x2e,type);
    put(&b,at,cont?g.contModel:misc?g.miscModel:fixed?g.staticModel:g.movableModel);
    put<Obj>(&b,at+8,&mesh);name(mesh,path);world[id]=&b;
}
// Notify a listener the way the game does, through slot 1 of its table.
template<class S,class E> U send(S& s,E& e,Obj src){
    using Call=U(*)(Obj,const E*,Obj);
    Call c[2];
    memcpy(c,*reinterpret_cast<Obj*>(&s),sizeof c);
    return c[1](&s,&e,src);
}
void fire(U stage=0,Obj src=&source){Event e{&cell,stage,0};send(sink,e,src);}
LONG64 count(Obj b){return read<LONG64>(b,8);}
U addOnID(size_t k,U local){return addOns[k].medium?0xfd000000u|(addOnIndex[k]<<16)|local:(addOnIndex[k]<<24)|local;}
void loadAddOns(U shift,bool last){
    for(U k=0;k<extras;++k){
        if(addOnIndex[k])world.erase(addOnID(k,addOns[k].probe));
        addOnIndex[k]=k==extras-1&&!last?0:3+shift+2*k;
        if(addOnIndex[k])form(probe[k],addOnID(k,addOns[k].probe),0x2c,probeMesh[k],addOns[k].path);
    }
}
// Clear what a finished start-up leaves behind.
void restart(){
    listening=false;swaps=0;sinks=0;
    slot(panelTable,0x40,&panelButtons);slot(panelTable,0x48,&panelPress);
}
int main(int argc,char**){
    const bool crates=argc<2;
    CHECK(rules.load("../dist/Data/SFSE/Plugins/GrabPropsSF.ini")&&rules.enabled&&rules.containers&&rules.hanging&&rules.fixedObjects&&!rules.lodgeOnly&&rules.modBases&&rules.modPlacements&&rules.deny.empty()&&!rules.oldModels);
    CHECK(!isInstalled("grabpropssf\\none.nif"));
    rules.containers=crates;rules.debug=false;hasMesh=&meshes;
    CHECK(std::is_sorted(std::begin(blocked),std::end(blocked))&&std::is_sorted(std::begin(blockedAddOns),std::end(blockedAddOns)));
    slot(refTable,0xb8,&addChange);slot(valueTable,0x48,&dirty);slot(panelTable,0x40,&panelButtons);slot(panelTable,0x48,&panelPress);
    g.handler=&handlerPtr;g.lookup=lookup;g.getAttach=getSource;g.source=&source;g.sourceTable=&tag[0];g.registerSink=subscribe;g.lock=lockCell;g.unlock=unlockCell;g.release=release;
    g.refTable=refTable;g.staticTable=&tag[1];g.staticModel=&tag[2];g.movableTable=&tag[3];g.movableModel=&tag[4];g.miscTable=&tag[5];g.miscModel=&tag[6];g.contTable=&tag[7];g.contModel=&tag[8];
    g.player=&playerPtr;g.resolve=resolve;g.activate=activate;g.getChanged=getChanged;g.changedSource=&changedSource;g.changedTable=&tag[9];g.panelTable=panelTable;g.panelButtons=panelTable[8];g.panelPress=panelTable[9];
    put(&source,0,g.sourceTable);put(&changedSource,0,g.changedTable);put(&handler,0x1590,Array{6,8,files});
    memcpy(file.mem+0x38,"GrabPropsItems.esm",19);put<U8>(&file,0x1b7,0xfe);put<std::uint16_t>(&file,0x21a,5);

    // every row of the catalog, with one placement each
    U containers=0,fixed=0,hung=0,prop=n,dlc=n,crate=n,crate2=n,cart=n,bag=n;
    std::set<U> ids;
    for(U k=0;k<n;++k){
        auto& f=forms[k];auto& e=entries[k];
        CHECK(f.item>=0x800&&f.item<0x1000&&ids.insert(f.item).second);
        CHECK(f.fixed||(!f.box&&!f.take&&!f.hung&&e.type==0x2c&&!strcmp(e.path,f.path)));
        CHECK(f.box||!f.take);
        made[f.item]=std::make_unique<Block>();form(*made[f.item],prefix|f.item,0x28,to[k],f.path);
        if(f.box){
            CHECK(f.box>=0x800&&f.box<0x1000&&ids.insert(f.box).second);
            made[f.box]=std::make_unique<Block>();form(*made[f.box],prefix|f.box,0x24,to[k],f.path);++containers;
        }
        fixed+=f.fixed;hung+=f.hung;
        if(!f.fixed){if(!e.base)dlc=k;else if(prop==n)prop=k;}
        else if(f.take){if(crate==n)crate=k;else if(crate2==n)crate2=k;}
        else if(f.box)cart=k;
        else if(!f.hung&&e.type==0x29&&!strncmp(f.path,"grabpropssf\\",12))bag=k;
        form(base[k],e.base?e.base:0x07000000u|k,e.type,from[k],e.path);put(&base[k],8,unit*2);
        refs[k]=&ref[k];put(&ref[k],0,Obj(g.refTable));put<U8>(&ref[k],0x2e,0x4a);put<U>(&ref[k],0x28,0xf00000+k);put<Obj>(&ref[k],0x98,&base[k]);put<Obj>(&ref[k],0xb0,&cell);
    }
    CHECK(prop<n&&dlc<n&&crate2<n&&cart<n&&bag<n&&hung&&ids.size()==n+containers);
    auto itemOf=[&](U k)->Obj{return made[forms[k].item].get();};
    auto boxOf=[&](U k)->Obj{return forms[k].box?made[forms[k].box].get():nullptr;};
    auto want=[&](U k){return crates&&forms[k].box?boxOf(k):itemOf(k);};
    put<U8>(&cell,0x2e,0x49);put<U>(&cell,0x28,0x1234);put(&cell,0x80,Array{n,n,refs});
    loadAddOns(0,true);

    // start-up: wrong message, companion missing or misplaced, a wrong form, a wrong mesh
    Message msg{"SFSE",2,0,nullptr};
    fire();CHECK(!swaps.load());
    onMessage(&msg);CHECK(!sinks);msg.type=3;
    auto saved=file.mem[0x38];file.mem[0x38]=Byte{0};onMessage(&msg);CHECK(!sinks);file.mem[0x38]=saved;
    put<std::uint16_t>(&file,0x21a,2);onMessage(&msg);CHECK(!sinks);put<std::uint16_t>(&file,0x21a,5);CHECK(findPrefix(&handler)==prefix);
    put<U8>(boxOf(crate),0x2e,0x28);onMessage(&msg);CHECK(!sinks&&!listening.load());put<U8>(boxOf(crate),0x2e,0x24);
    put<U8>(itemOf(prop),0x2e,0x2c);onMessage(&msg);CHECK(!sinks);put<U8>(itemOf(prop),0x2e,0x28);
    put<Obj>(itemOf(prop),0x100,&to[bag]);onMessage(&msg);CHECK(!sinks&&!items[0]);put<Obj>(itemOf(prop),0x100,&to[prop]);

    // without our meshes, and with FixedObjects=0, only what can already move is converted
    auto tryKind=[&](U k){Obj got=match(0x777777,read<U>(&base[k],0x28),entries[k].type,entries[k].path);return got;};
    noMeshes=true;onMessage(&msg);CHECK(listening.load()&&activeKinds>n-fixed&&activeKinds<n);
    CHECK(tryKind(prop)==itemOf(prop)&&tryKind(dlc)==itemOf(dlc)&&!tryKind(bag)&&!tryKind(crate));
    for(U k=0;k<n;++k)CHECK((tryKind(k)!=nullptr)==!(forms[k].fixed&&!strncmp(forms[k].path,"grabpropssf\\",12)));
    noMeshes=false;restart();rules.fixedObjects=false;onMessage(&msg);CHECK(activeKinds==n-fixed);
    for(U k=0;k<n;++k)CHECK((tryKind(k)!=nullptr)==!forms[k].fixed);
    rules.fixedObjects=true;restart();
    onMessage(&msg);onMessage(&msg);
    CHECK(sinks==(crates?2:1)&&listening.load()&&activeKinds==n&&(panelTable[8]!=g.panelButtons)==crates&&(panelTable[9]!=g.panelPress)==crates);

    // cell events that are not ours
    fire(0,&file);for(U stage:{1u,2u,3u,4u})fire(stage);CHECK(!swaps.load()&&!depth);
    rules.lodgeOnly=true;fire();CHECK(!swaps.load());rules.lodgeOnly=false;
    rules.excludeCell.insert(0x1234);fire();CHECK(!swaps.load());rules.excludeCell.clear();
    // single placements that must be left alone
    for(U k:{prop,bag,crate}){
        auto go=[&]{return convert(&ref[k],0x1234);};
        const U id=read<U>(&ref[k],0x28);
        rules.excludeRef.insert(id);CHECK(!go());rules.excludeRef.clear();
        rules.excludeBase.insert(entries[k].base);CHECK(!go());rules.excludeBase.clear();
        rules.deny.insert(entries[k].path);CHECK(!go());rules.deny.clear();
        for(U flags:{0x800u,0x20u}){put(&ref[k],0x20,flags);CHECK(!go());}
        put<U>(&ref[k],0x20,0);
        put<U8>(&ref[k],0x2e,0x4b);CHECK(!go());put<U8>(&ref[k],0x2e,0x4a);
        put<Obj>(&base[k],0xf0,&from[cart]);CHECK(!go());put<Obj>(&base[k],0xf0,&from[k]);
        const U8 other=entries[k].type==0x29?U8(0x2c):U8(0x29);
        put<U8>(&base[k],0x2e,other);CHECK(!go());put<U8>(&base[k],0x2e,entries[k].type);
        for(U i:{0xff007777u,blocked[0],blocked[std::size(blocked)-1]}){put(&ref[k],0x28,i);CHECK(!go());}
        put(&ref[k],0x28,id);
    }
    for(U id:blocked)CHECK(isBlocked(id));
    put<Obj>(&base[prop],0x180,&file);CHECK(!convert(&ref[prop],0x1234));put<Obj>(&base[prop],0x180,nullptr); // destructible
    rules.hanging=false;for(U k=0;k<n;++k)CHECK((tryKind(k)!=nullptr)==!forms[k].hung);rules.hanging=true;
    CHECK(!swaps.load()&&!depth);

    // everything at once, then again
    fire();CHECK(swaps.load()==n&&!depth);fire();CHECK(swaps.load()==n);
    for(U k=0;k<n;++k)CHECK(read<Obj>(&ref[k],0x98)==want(k)&&count(&base[k])==unit&&count(want(k))==unit*2&&!read<U>(&ref[k],0x20));
    const LONG64 held=count(want(bag));
    CHECK(!assign(&ref[bag],&base[prop],itemOf(prop))&&count(want(bag))==held); // changed by someone else meanwhile

    // a mod's own base with one of the game's meshes, fixed and movable
    put(&modRef,0,Obj(g.refTable));put<U8>(&modRef,0x2e,0x4a);put<U>(&modRef,0x28,0x0b000999);refs[0]=&modRef;put(&cell,0x80,Array{1,n,refs});
    U more=n;
    for(U k:{prop,bag}){
        form(modBase,0x0b000123,entries[k].type,modMesh,entries[k].path);put(&modBase,8,unit*4);put<Obj>(&modRef,0x98,&modBase);
        rules.modBases=false;fire();CHECK(swaps.load()==more);rules.modBases=true;
        rules.modPlacements=false;fire();CHECK(swaps.load()==more);rules.modPlacements=true;
        fire();CHECK(swaps.load()==++more&&read<Obj>(&modRef,0x98)==want(U(byMesh.at(meshKey(entries[k].type,entries[k].path)))));
    }
    // add-on exclusions at any load index, one add-on missing, one that is not what it seems
    for(U shift:{0u,40u}){
        loadAddOns(shift,false);findAddOns();
        size_t found=0;
        for(U key:blockedAddOns){
            const size_t k=(key>>24)-1;
            if(!addOnIndex[k])continue;
            CHECK(isBlocked(addOnID(k,key&0xffffff)));++found;
        }
        CHECK(found>1000&&!isBlocked(addOnID(0,1))&&!isBlocked(0xfe001001));
    }
    name(probeMesh[0],"x.nif");findAddOns();CHECK(!isBlocked(addOnID(0,blockedAddOns[0]&0xffffff)));
    if(!crates){std::cout<<"Passed "<<n<<" kinds with Containers=0\n";return 0;}

    // the container panel
    Buttons buttons;Press press;
    memcpy(&buttons,&panelTable[8],8);memcpy(&press,&panelTable[9],8);
    for(size_t at:{0x60,0x80,0xa0,0xc0})put(&data,at,Obj(valueTable));
    auto enabled=[&](signed char i=0){bool r=buttons(&panel,&data,i,nullptr);return r&&read<U8>(&data,0x78)&&read<U8>(&data,0xb8);};
    put<U>(&panel,0x48,76);CHECK(!enabled());                  // nothing in view
    put<U>(&panel,0x48,77);panelRow=crate;CHECK(enabled());    // empty crate
    put<U8>(&data,0x78,0);CHECK(!enabled(1));
    panelRow=cart;CHECK(!enabled());panelRow=bag;CHECK(!enabled()); // a cart is never an item
    panelRow=crate;
    Block entry[2];
    put<Obj>(&ref[crate],0xa0,&list);put(&list,0x28,Array{1,1,reinterpret_cast<Obj*>(&entry[0])});put<U>(&entry[0],0x10,3);
    CHECK(!enabled());press(&panel,0,false);CHECK(gameTake==1&&!took); // something inside: the game takes that
    put<U>(&entry[0],0x10,0);CHECK(enabled());
    put<U>(&player,0xf54,3);CHECK(!enabled());press(&panel,0,false);CHECK(gameTake==2&&!took);put<U>(&player,0xf54,0); // while dragging
    press(&panel,1,false);CHECK(gameTake==3&&!took);           // Transfer is untouched
    pickFails=true;CHECK(press(&panel,0,false)&&took==1&&read<Obj>(&ref[crate],0x98)==itemOf(crate));pickFails=false; // stays usable as an item
    panelRow=crate2;CHECK(press(&panel,0,false)&&took==2&&!bad);
    CHECK(count(boxOf(crate))==unit&&count(itemOf(crate))==unit*2&&count(&ref[crate])==0&&!depth);
    // dropping it
    put(&dropped,0,Obj(g.refTable));put<U8>(&dropped,0x2e,0x4a);put<U>(&dropped,0x28,0xff000123);put(&dropped,0x98,itemOf(crate));world[0xff000123]=&dropped;
    Changed e{0x14,0,prefix|forms[crate].item,2,0xff000123};
    send(changedSink,e,&changedSource);CHECK(!changes&&read<Obj>(&dropped,0x98)==itemOf(crate)); // a stack
    e.count=1;e.to=0x55;send(changedSink,e,&changedSource);CHECK(!changes);                      // given to a container
    e.to=0;e.base=prefix|forms[bag].item;send(changedSink,e,&changedSource);CHECK(!changes);     // some other item
    e.base=prefix|forms[crate].item;send(changedSink,e,&changedSource);CHECK(changes==1&&read<Obj>(&dropped,0x98)==boxOf(crate)&&!bad);
    send(changedSink,e,&changedSource);CHECK(changes==1);
    std::cout<<"Passed "<<n<<" kinds ("<<n-fixed<<" movable, "<<fixed<<" fixed, "<<hung<<" of them hanging), "<<containers<<" containers, "
             <<std::size(blocked)<<" + "<<std::size(blockedAddOns)<<" exclusions, start-up faults, missing meshes, add-on indices, reference counts and the container panel.\n";
}
