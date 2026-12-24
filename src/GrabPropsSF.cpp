#include "Common.h"
#include <atomic>
#include <iterator>

namespace gp {
struct Entry {U base,local; const char* path;}; // base 0: an add-on's prop, matched by mesh
struct AddOn {const char* name; bool medium; U probe; const char* path;};
#include "../build/Catalog.h"
struct Game {
    Obj* handler;
    Obj (*lookup)(U);
    Obj (*getAttach)();
    Obj source,sourceTable;
    void (*registerSink)(Obj,Obj);
    void (*lock)(Obj);
    void (*unlock)(Obj);
    std::uint64_t (*release)(Obj);
    Obj refTable,staticTable,staticModel,miscTable,miscModel;
};
Game g{};
struct Array { U size,capacity; Obj* data; };
static_assert(sizeof(Array)==16);
std::array<Obj,std::size(entries)> items{};
std::atomic<bool> listening{};
std::atomic<U> seen{}, swaps{};
constexpr bool lodge(U id) {return id==0x1518e4||id==0x1518db||id==0x1518d8;}
inline bool usable(Obj p) {return p && (reinterpret_cast<Ptr>(p)&7)==0;}
inline bool validArray(Array a, U cap){
    return a.size<=a.capacity && a.capacity<=cap && (!a.size||usable(a.data));
}
// Only read a fixed string on a checked engine component.
std::string pathOf(Obj base,size_t component,Obj table) {
    if(read<Obj>(base,component)!=table)return {};
    Obj entry=read<Obj>(base,component+8);
    for(int depth=0;usable(entry)&&depth<8;++depth){
        if(read<U8>(entry,0x14)&2){entry=read<Obj>(entry,8);continue;}
        U n=read<U>(entry,8);
        if(!n||n>1024)return {};
        auto s=static_cast<const char*>(entry)+0x18;
        return modelKey(std::string_view(s,strnlen_s(s,n)));
    }
    return {};
}
// The companion is a small master. Resolve its assigned FE index every launch.
U findPrefix(Obj handler) {
    if(!usable(handler))return 0;
    auto a=read<Array>(handler,0x1590);
    if(!validArray(a,0x4000)||a.size>4096)return 0;
    for(U i=0;i<a.size;++i) {
        Obj file=a.data[i];
        if(!usable(file))continue;
        constexpr char name[]="GrabPropsItems.esm";
        auto actual=static_cast<const char*>(file)+0x38;
        if(_strnicmp(name,actual,sizeof name)!=0)continue;
        U index=read<std::uint16_t>(file,0x21a);
        if(read<U8>(file,0x1b7)!=0xfe||index>=4096||index!=i)return 0;
        return 0xfe000000u|(index<<12);
    }
    return 0;
}
bool bindItems(U prefix) {
    if((prefix&0xff000fff)!=0xfe000000)return false;
    decltype(items) temp{};
    for(size_t i=0;i<temp.size();i++){
        const Entry& e=entries[i];
        const U id=prefix|e.local;
        Obj item=g.lookup(id);
        if(!usable(item)||read<Obj>(item,0)!=g.miscTable||read<U>(item,0x28)!=id||
           read<U8>(item,0x2e)!=0x28||(read<U>(item,0x20)&0x20)){
            note("Missing or invalid MISC %08X. Check the companion version.",id);
            return false;
        }
        auto mesh=pathOf(item,0xf8,g.miscModel);
        if(mesh!=e.path){
            note("MISC %08X mesh mismatch. Expected %s, got '%s'.",id,e.path,mesh.c_str());
            return false;
        }
        temp[i]=item;
    }
    items=temp;
    return true;
}
// Official add-ons load at a different index for everyone. Find each one through
// a prop it is known to define, so its scripted or linked placements can be skipped.
std::array<U8,256> fullOwner{},mediumOwner{}; // add-on number from 1, or 0
void findAddOns() {
    fullOwner={};mediumOwner={};
    for(size_t n=0;n<std::size(addOns);++n) {
        const AddOn& a=addOns[n];
        U found=0;
        for(U i=a.medium?0u:1u;i<(a.medium?0x100u:0xfdu)&&!found;++i) {
            const U id=a.probe|(a.medium?0xfd000000u|(i<<16):i<<24);
            Obj form=g.lookup(id);
            if(!usable(form)||read<Obj>(form,0)!=g.staticTable||read<U>(form,0x28)!=id||
               pathOf(form,0xe8,g.staticModel)!=a.path)continue;
            (a.medium?mediumOwner:fullOwner)[i]=static_cast<U8>(n+1);
            found=id;
        }
        if(found)note("%s found through %08X. Its exclusions are active.",a.name,found);
        else note("%s is not loaded.",a.name);
    }
}
bool isBlocked(U id) {
    const U top=id>>24;
    if(!top)return std::binary_search(std::begin(blocked),std::end(blocked),id);
    const U owner=top==0xfd?mediumOwner[(id>>16)&0xff]:fullOwner[top];
    const U key=(owner<<24)|(id&(top==0xfd?0xffffu:0xffffffu));
    return owner&&std::binary_search(std::begin(blockedAddOns),std::end(blockedAddOns),key);
}
Obj match(U refID,U baseID,const std::string& path) {
    if(!rules.accepts(refID,baseID,path))return nullptr;
    bool vanilla=(baseID>>24)==0;
    if(!vanilla&&(!rules.modBases||(baseID>>24)==0xff))return nullptr;
    // Exact base preserves material variants. An unknown mod base with a
    // supported mesh gets the first variant of that mesh in the catalog.
    for(size_t i=0;i<items.size();++i) {
        auto& e=entries[i];
        if((!vanilla||baseID==e.base)&&path==e.path)return items[i];
    }
    return nullptr;
}
// Normal load-time assignment in 63144 +C68..+C95 retains a strong TESForm
// pointer with packed increment 0x80000200001 and releases via 38742.
// Avoid SetObjectReference (63400) which may clear extra data / mark change 80.
// Called only under the cell's exclusive lock during its pre-attach event.
bool assign(Obj ref,Obj old,Obj item) noexcept {
    if(!usable(item)||old==item)return false;
    auto* slot=reinterpret_cast<Obj volatile*>(static_cast<Byte*>(ref)+0x98);
    auto* counts=reinterpret_cast<volatile LONG64*>(static_cast<Byte*>(item)+8);
    InterlockedExchangeAdd64(counts,0x80000200001LL);
    if(InterlockedCompareExchangePointer(slot,item,old)!=old) {
        g.release(item);
        return false;
    }
    g.release(old);
    return true;
}
bool convert(Obj ref,U cellID) {
    if(!usable(ref)||read<Obj>(ref,0)!=g.refTable||read<U8>(ref,0x2e)!=0x4a)return false;
    const U id=read<U>(ref,0x28);
    const bool sample=lodge(id);
    if(!id||(id>>24)==0xff||(!rules.modPlacements&&(id>>24)!=0)||
       (rules.lodgeOnly&&(!sample||cellID!=0x6bb29)))return false;
    auto old=read<Obj>(ref,0x98);
    if(!usable(old))return false;
    const U base=read<U>(old,0x28), flags=read<U>(ref,0x20);
    if(sample&&rules.debug)note("Lodge %08X base=%08X type=%02X flags=%08X",id,base,unsigned(read<U8>(old,0x2e)),flags);
    if(read<U8>(old,0x2e)!=0x2c||read<Obj>(old,0)!=g.staticTable)return false;
    if((flags&0x820)||(read<U>(old,0x20)&0x20)||read<Obj>(old,0x180)||isBlocked(id))return false;
    auto mesh=pathOf(old,0xe8,g.staticModel);
    auto item=match(id,base,mesh);
    if(!item) {
        if(sample&&rules.debug)note("Lodge %08X excluded or unmatched mesh '%s'",id,mesh.c_str());
        return false;
    }
    if(!assign(ref,old,item))return false;
    auto count=swaps.fetch_add(1,std::memory_order_relaxed)+1;
    if(rules.debug&&(sample||count<=8))
        note("Assigned ref=%08X MSTT=%08X MISC=%08X",id,base,read<U>(item,0x28));
    return true;
}
struct CellLock {
    Obj lock;
    explicit CellLock(Obj cell):lock(static_cast<Byte*>(cell)+0x118){g.lock(lock);}
    ~CellLock(){g.unlock(lock);}
    CellLock(const CellLock&)=delete;
    CellLock& operator=(const CellLock&)=delete;
};
struct Event {Obj cell; U type; U pad;};
static_assert(sizeof(Event)==0x10);
void attach(const Event& e) {
    if(e.type!=0||!usable(e.cell)||!rules.enabled||read<U8>(e.cell,0x2e)!=0x49)return;
    U id=read<U>(e.cell,0x28);
    if(!id||rules.excludeCell.contains(id)||(rules.lodgeOnly&&id!=0x6bb29))return;
    U changed=0,total=0;
    {
        CellLock guard(e.cell);
        auto refs=read<Array>(e.cell,0x80);
        if(!validArray(refs,0x100000)){
            note("Cell %08X skipped. Unexpected reference array size %u / %u",id,refs.size,refs.capacity);
            return;
        }
        total=refs.size;
        for(U k=0;k<total;++k)if(convert(refs.data[k],id))++changed;
    }
    if(rules.debug&&(seen.fetch_add(1)<5||changed||id==0x6bb29))
        note("Pre-attach cell=%08X refs=%u converted=%u",id,total,changed);
}
// The game calls slot 1 of a BSTEventSink. The table is written out so the
// layout does not depend on how a compiler arranges virtual destructors.
struct Sink;
struct SinkTable {
    Obj (*destroy)(Sink*,U);
    U (*process)(Sink*,const Event*,Obj);
};
struct Sink {const SinkTable* table;};
Obj onDestroy(Sink* self,U) noexcept {return self;}
U onCell(Sink*,const Event* e,Obj source) noexcept {
    if(e&&source==g.source&&listening.load(std::memory_order_acquire)){
        try {attach(*e);} catch(...){note("Could not finish cell event");}
    }
    return 0; // continue notifying other listeners
}
constexpr SinkTable sinkTable{&onDestroy,&onCell};
Sink sink{&sinkTable};
struct Message {const char* sender; U type,length; void* data;};
struct Messaging {U version; bool (*subscribe)(U,const char*,void (*)(Message*));};
void onMessage(Message* message) noexcept {
    if(!message||message->type!=3||listening.load())return;
    try {
        U prefix=findPrefix(*g.handler);
        if(!prefix){note("Inactive. Enable GrabPropsItems.esm as a small master in MO2's Plugins tab.");return;}
        if(!bindItems(prefix)){note("Inactive. Inventory catalog verification failed.");return;}
        auto source=g.getAttach();
        if(!source||source!=g.source||read<Obj>(source,0)!=g.sourceTable) {
            note("Inactive. CellAttachDetachEvent source mismatch.");return;
        }
        findAddOns();
        listening.store(true,std::memory_order_release);
        g.registerSink(source,&sink);
        note("Ready. GrabPropsItems.esm %08X, %zu inventory items, %zu enabled mesh paths, %zu exclusions. Listening for cell attach.",
             prefix,items.size(),rules.allow.size(),std::size(blocked)+std::size(blockedAddOns));
    } catch(...){listening.store(false);note("Inactive. Error during SFSE data load.");}
}
}
#include "Install.inl"
