#define GP_TEST
#include "../src/GrabPropsSF.cpp"
#include <iostream>
#include <vector>
using namespace gp;
#define CHECK(x) do{if(!(x)){std::cout<<"FAILED line "<<__LINE__<<": " #x "\n";return 1;}}while(0)
struct alignas(16) Block {Byte mem[0x380]{};};
struct alignas(16) Large {Byte mem[0x1800]{};};
constexpr size_t n=std::size(entries),m=std::size(forms); constexpr U prefix=0xfe005000; constexpr LONG64 unit=0x80000200001LL;
Large handler,player; Block source,changedSource,cell,file,ref[n],base[n],item[m],from[n],to[m],tag[12],panel,data,dropped,list;
Obj handlerPtr=&handler,playerPtr=&player,refs[n],files[6]{nullptr,nullptr,nullptr,nullptr,nullptr,&file};
int depth=0,panelDepth=0,sinks=0,took=0,changes=0,gameTake=0; bool pickFails=false; bool bad=false;
Obj getSource(){return &source;} Obj getChanged(){return &changedSource;}
Obj lookup(U id){if(id==0xff000123)return &dropped;return id<prefix+0x800||id>=prefix+0x800+m?nullptr:&item[id-prefix-0x800];}
void subscribe(Obj,Obj){++sinks;}
void lockC(Obj){++depth;} void unlockC(Obj){--depth;}
std::uint64_t release(Obj f){return static_cast<std::uint64_t>(InterlockedExchangeAdd64(reinterpret_cast<volatile LONG64*>(static_cast<Byte*>(f)+8),-unit)-unit);}
Obj* resolve(Obj* out,const U* h){*out=*h==77?&ref[panelDepth]:nullptr;if(*out)InterlockedExchangeAdd64(reinterpret_cast<volatile LONG64*>(static_cast<Byte*>(*out)+8),unit);return out;}
bool activate(Obj p,Obj* r){if(p!=&player||read<U8>(read<Obj>(*r,0x98),0x2e)!=0x28)bad=true;++took;if(!pickFails)put<U>(*r,0x20,0x820);return !pickFails;}
bool gameButtons_(Obj,Obj d,signed char i,Obj*){if(i==0){put<U8>(d,0x78,0);put<U8>(d,0xb8,0);}return i<2;}
bool gamePress_(Obj,signed char,bool){++gameTake;return true;}
void addChange(Obj r,U f){if(f!=0x80||r!=&dropped)bad=true;++changes;}
void dirty(Obj,bool){}
Obj refTable[64],valueTable[16],panelTable[16];
void str(Block& b,const char* s){put<U>(&b,8,U(strlen(s)));memcpy(b.mem+0x18,s,strlen(s)+1);}
template<class S,class E> U send(S& s,E& e,Obj src){using Call=U(*)(Obj,const E*,Obj);Call c[2];memcpy(c,*reinterpret_cast<Obj*>(&s),sizeof c);return c[1](&s,&e,src);}
void fire(){Event e{&cell,0,0};send(sink,e,&source);}
LONG64 count(Block& b){return read<LONG64>(&b,8);}
int main(){
    CHECK(rules.load("../mod/SFSE/Plugins/GrabStaticsTest.ini")&&rules.allow.size()==n&&rules.lodgeOnly);
    CHECK(std::is_sorted(std::begin(blocked),std::end(blocked)));
    void (*ac)(Obj,U)=&addChange; memcpy(&refTable[0xb8/8],&ac,8); void (*dv)(Obj,bool)=&dirty; memcpy(&valueTable[0x48/8],&dv,8);
    bool (*gb)(Obj,Obj,signed char,Obj*)=&gameButtons_; bool (*gq)(Obj,signed char,bool)=&gamePress_; memcpy(&panelTable[8],&gb,8);memcpy(&panelTable[9],&gq,8);
    g.handler=&handlerPtr;g.lookup=lookup;g.getAttach=getSource;g.source=&source;g.sourceTable=&tag[0];g.registerSink=subscribe;g.lock=lockC;g.unlock=unlockC;g.release=release;
    g.refTable=refTable;g.staticTable=&tag[1];g.staticModel=&tag[2];g.movableTable=&tag[3];g.movableModel=&tag[4];g.miscTable=&tag[5];g.miscModel=&tag[6];g.contTable=&tag[7];g.contModel=&tag[8];
    g.player=&playerPtr;g.resolve=resolve;g.activate=activate;g.getChanged=getChanged;g.changedSource=&changedSource;g.changedTable=&tag[9];g.panelTable=panelTable;g.panelButtons=panelTable[8];g.panelPress=panelTable[9];
    put(&source,0,g.sourceTable);put(&changedSource,0,g.changedTable);put(&handler,0x1590,Array{6,8,files});memcpy(file.mem+0x38,"GrabStaticsTest.esm",20);put<U8>(&file,0x1b7,0xfe);put<std::uint16_t>(&file,0x21a,5);
    for(U k=0;k<m;++k){auto& e=forms[k];bool c=e.type==0x24;put(&item[k],0,c?g.contTable:g.miscTable);put(&item[k],8,unit);put(&item[k],0x28,prefix|e.local);put<U8>(&item[k],0x2e,e.type);
        put(&item[k],c?0x110:0xf8,c?g.contModel:g.miscModel);put(&item[k],c?0x118:0x100,&to[k]);str(to[k],e.path);}
    int boxes=0,movables=0;
    for(U k=0;k<n;++k){auto& e=entries[k];refs[k]=&ref[k];bool v=e.type==0x2c;movables+=v;boxes+=forms[e.form].type==0x24;
        put(&ref[k],0,g.refTable);put<U8>(&ref[k],0x2e,0x4a);put<U>(&ref[k],0x28,0x900000+k);put(&ref[k],0x98,&base[k]);put(&ref[k],0xb0,&cell);
        put(&base[k],0,v?g.movableTable:g.staticTable);put(&base[k],8,unit*2);put(&base[k],0x28,e.base);put<U8>(&base[k],0x2e,e.type);put(&base[k],0xe8,v?g.movableModel:g.staticModel);put(&base[k],0xf0,&from[k]);str(from[k],e.path);}
    CHECK(boxes==5&&movables==1&&std::size(pairs)==4);
    for(auto& p:pairs)CHECK(forms[p.box].type==0x24&&forms[p.item].type==0x28&&!strcmp(forms[p.box].path,forms[p.item].path));
    put<U8>(&cell,0x2e,0x49);put<U>(&cell,0x28,0x1234);put(&cell,0x80,Array{n,n,refs});
    // a form of the wrong kind stops everything
    put<U8>(&item[14],0x2e,0x28); Message msg{"SFSE",3,0,nullptr};onMessage(&msg);CHECK(!sinks&&!listening.load());put<U8>(&item[14],0x2e,0x24);
    onMessage(&msg);CHECK(sinks==2&&listening.load()&&panelTable[8]!=g.panelButtons&&panelTable[9]!=g.panelPress);
    fire();CHECK(!swaps.load()); // another cell: Lodge only
    put<U>(&cell,0x28,0x6bb29);
    put<U8>(&base[1],0x2e,0x2c);put<U>(&ref[2],0x28,blocked[0]);str(from[3],"other.nif");put<U>(&ref[4],0x20,0x800);
    fire();CHECK(swaps.load()==n-4&&!depth);
    put<U8>(&base[1],0x2e,0x29);put<U>(&ref[2],0x28,0x900002);str(from[3],entries[3].path);put<U>(&ref[4],0x20,0);
    fire();fire();CHECK(swaps.load()==n);
    for(size_t k=0;k<n;++k)CHECK(read<Obj>(&ref[k],0x98)==&item[entries[k].form]&&count(base[k])==unit&&count(item[entries[k].form])==unit*2);
    // the container panel
    Buttons buttons;Press press;memcpy(&buttons,&panelTable[8],8);memcpy(&press,&panelTable[9],8);
    for(size_t at:{0x60,0x80,0xa0,0xc0})put(&data,at,Obj(valueTable));
    auto enabled=[&](signed char i=0){bool made=buttons(&panel,&data,i,nullptr);return made&&read<U8>(&data,0x78)&&read<U8>(&data,0xb8);};
    size_t crate=14,bag=12,cart=17; CHECK(forms[entries[crate].form].type==0x24&&entries[cart].type==0x2c&&forms[entries[cart].form].type==0x24);
    put<U>(&panel,0x48,76);CHECK(!enabled());                       // nothing in view
    put<U>(&panel,0x48,77);panelDepth=int(crate);CHECK(enabled());  // empty crate
    put<U8>(&data,0x78,0);CHECK(!enabled(1));
    panelDepth=int(cart);CHECK(!enabled());panelDepth=int(bag);CHECK(!enabled());  // the cart is never an item
    panelDepth=int(crate);Block entry[2];put(&ref[crate],0xa0,&list);put(&list,0x28,Array{1,1,reinterpret_cast<Obj*>(&entry[0])});put<U>(&entry[0],0x10,3);
    CHECK(!enabled());press(&panel,0,false);CHECK(gameTake==1&&!took); // something inside: the game takes that
    put<U>(&entry[0],0x10,0);CHECK(enabled());
    put<U>(&player,0xf54,3);CHECK(!enabled());press(&panel,0,false);CHECK(gameTake==2&&!took);put<U>(&player,0xf54,0); // while dragging
    press(&panel,1,false);CHECK(gameTake==3&&!took);                 // Transfer is untouched
    const U box=entries[crate].form,own=box+1;
    pickFails=true;CHECK(press(&panel,0,false)&&took==1&&read<Obj>(&ref[crate],0x98)==&item[own]);pickFails=false; // stays usable as an item
    panelDepth=int(crate+1);CHECK(press(&panel,0,false)&&took==2&&!bad);
    CHECK(count(item[box])==unit&&count(item[own])==unit*2&&count(ref[crate])==0&&!depth);
    // dropping it
    put(&dropped,0,g.refTable);put<U8>(&dropped,0x2e,0x4a);put<U>(&dropped,0x28,0xff000123);put(&dropped,0x98,&item[own]);
    Changed e{0x14,0,prefix|forms[own].local,2,0xff000123};send(changedSink,e,&changedSource);CHECK(!changes&&read<Obj>(&dropped,0x98)==&item[own]); // a stack
    e.count=1;e.to=0x55;send(changedSink,e,&changedSource);CHECK(!changes);   // given to a container
    e.to=0;e.base=prefix|0x80c;send(changedSink,e,&changedSource);CHECK(!changes); // some other item
    e.base=prefix|forms[own].local;send(changedSink,e,&changedSource);CHECK(changes==1&&read<Obj>(&dropped,0x98)==&item[box]&&!bad);
    send(changedSink,e,&changedSource);CHECK(changes==1);
    std::cout<<"Passed "<<n<<" objects, "<<m<<" forms, "<<std::size(pairs)<<" crates\n";
}
