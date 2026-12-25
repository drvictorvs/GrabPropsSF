// Containers that can also be taken. In the world a crate is a container (CONT).
// The game's quick-look panel has two buttons: Take (0), for what is inside, and
// Transfer (1). Take is off for an empty container. For our crates it is turned
// back on and takes the crate, which becomes an item (MISC) at that moment.
// Dropping the item turns it into a container again.
struct CountedLock { // BSReadWriteLock beside the inventory
    Obj lock;
    explicit CountedLock(Obj ref):lock(static_cast<Byte*>(ref)+0xa8){g.lock(lock);}
    ~CountedLock(){g.unlock(lock);}
    CountedLock(const CountedLock&)=delete;
    CountedLock& operator=(const CountedLock&)=delete;
};
constexpr size_t none=~size_t{};
// Row of a crate that can be taken, from its container or its item.
size_t rowOf(Obj form,const decltype(items)& side) {
    if(usable(form))for(size_t i=0;i<kindCount;++i)if(forms[i].take&&side[i]==form)return i;
    return none;
}
bool isPlaced(Obj ref) {return usable(ref)&&read<Obj>(ref,0)==g.refTable&&read<U8>(ref,0x2e)==0x4a&&!(read<U>(ref,0x20)&0x820);}
bool isEmpty(Obj ref) {
    CountedLock guard(ref);
    Obj list=read<Obj>(ref,0xa0);
    if(!list)return true; // the list is made when something is first put in
    auto a=read<Array>(list,0x28);
    if(!validArray(a,0x100000))return false;
    for(U i=0;i<a.size;++i)
        if(read<U>(reinterpret_cast<Byte*>(a.data)+0x28*size_t(i),0x10))return false;
    return true;
}
// The crate this panel is showing, if it can be taken now.
struct Shown {
    Obj ref=nullptr; size_t row=none;
    explicit Shown(Obj panel) {
        U handle=read<U>(panel,0x48);
        g.resolve(&ref,&handle);
        if(isPlaced(ref))row=rowOf(read<Obj>(ref,0x98),boxes);
        if(row!=none&&!isEmpty(ref))row=none;
    }
    ~Shown(){if(ref)g.release(ref);}
    Shown(const Shown&)=delete;
    Shown& operator=(const Shown&)=delete;
};
bool isHolding() {Obj p=*g.player;return !p||read<U>(p,0xf54)!=0;} // the player is dragging something
template<class R,class... A> R method(Obj self,size_t slot,A... a) {
    using F=R(*)(Obj,A...); F f; memcpy(&f,read<Byte*>(self,0)+slot,sizeof f); return f(self,a...);
}
// A value in the panel's button data. Same steps as the game: 86556 +2E2..+2AA.
void setShown(Obj value,bool on) {
    Obj owner=read<Obj>(value,8);
    if(owner&&method<bool>(owner,0x28))method<void>(owner,0x10,value);
    if(read<U8>(value,0x18)==U8(on))return;
    put<U8>(value,0x18,U8(on));
    method<void>(value,0x48,true);
}
using Buttons=bool(*)(Obj,Obj,signed char,Obj*);
using Press=bool(*)(Obj,signed char,bool);
Buttons gameButtons=nullptr;
Press gamePress=nullptr;
bool onButtons(Obj self,Obj data,signed char index,Obj* ref) noexcept {
    bool made=gameButtons(self,data,index,ref);
    if(made&&index==0&&usable(data)&&!isHolding()){
        try {
            if(Shown crate(self);crate.row!=none){
                setShown(static_cast<Byte*>(data)+0x60,true); // enabled
                setShown(static_cast<Byte*>(data)+0xa0,true); // visible
            }
        } catch(...){}
    }
    return made;
}
bool onPress(Obj self,signed char index,bool alternate) noexcept {
    if(index==0&&!isHolding()){
        try {
            if(Shown crate(self);crate.row!=none){
                const U id=read<U>(crate.ref,0x28);
                Obj box=boxes[crate.row],item=items[crate.row];
                if(assign(crate.ref,box,item)){
                    Obj ref=crate.ref;
                    bool done=g.activate(*g.player,&ref);
                    bool here=isPlaced(crate.ref)&&read<Obj>(crate.ref,0xb0);
                    note("Take crate ref=%08X item=%08X result=%d still here=%d",id,read<U>(item,0x28),int(done),int(here));
                    return true;
                }
            }
        } catch(...){note("Could not take a crate");}
    }
    return gamePress(self,index,alternate);
}
struct Changed {U from,to,base; std::int32_t count; U ref;}; // TESContainerChangedEvent, as sent by 63569
struct ChangedSink;
struct ChangedTable {Obj (*destroy)(ChangedSink*,U); U (*process)(ChangedSink*,const Changed*,Obj);};
struct ChangedSink {const ChangedTable* table;};
Obj onChangedDestroy(ChangedSink* self,U) noexcept {return self;}
U onChanged(ChangedSink*,const Changed* e,Obj) noexcept {
    if(!e||e->from!=0x14||e->to||!e->ref||(e->base>>24)!=0xfe)return 0;
    try {
        Obj item=g.lookup(e->base);
        const size_t row=rowOf(item,items);
        if(row==none)return 0;
        Obj ref=g.lookup(e->ref);
        bool ok=false;
        // Several crates dropped at once are one object, so they stay an item.
        if(e->count==1&&isPlaced(ref)&&read<Obj>(ref,0x98)==item&&assign(ref,item,boxes[row])){
            method<void>(ref,0xb8,U(0x80)); // save the new base with the object
            ok=true;
        }
        note("Dropped crate ref=%08X item=%08X count=%d container again=%d",e->ref,e->base,int(e->count),int(ok));
    } catch(...){note("Could not turn a dropped crate into a container");}
    return 0;
}
constexpr ChangedTable changedSinkTable{&onChangedDestroy,&onChanged};
ChangedSink changedSink{&changedSinkTable};
void startContainers() {
    auto source=g.getChanged();
    if(!source||source!=g.changedSource||read<Obj>(source,0)!=g.changedTable){note("Crates cannot be taken: inventory event mismatch.");return;}
    Obj* slot=g.panelTable+8; // slots 40 (button data) and 48 (button pressed)
    if(slot[0]!=g.panelButtons||slot[1]!=g.panelPress){note("Crates cannot be taken: another plugin changed the container panel.");return;}
    memcpy(&gameButtons,&slot[0],8);memcpy(&gamePress,&slot[1],8);
    DWORD old=0;
    if(!VirtualProtect(slot,16,PAGE_READWRITE,&old)){note("Crates cannot be taken: the panel is write-protected.");return;}
    Buttons a=&onButtons;Press b=&onPress;
    memcpy(&slot[0],&a,8);memcpy(&slot[1],&b,8);
    VirtualProtect(slot,16,old,&old);
    g.registerSink(source,&changedSink);
    note("Crates can be taken when empty.");
}
