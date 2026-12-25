namespace gp {
// Pin every ID to the checked build. Ignore all other runtimes.
struct Library {
    Byte* image;
    size_t size;
    std::ifstream in;
    bool ok=false;
    Library(Byte* start,size_t n,const fs::path& file):image(start),size(n),in(file,std::ios::binary) {
        U hdr[24]{};
        if(!in.read(reinterpret_cast<char*>(hdr),96))return;
        ok=hdr[0]==5 && hdr[1]==1 && hdr[2]==16 && hdr[3]==244 && hdr[4]==0
            && !memcmp(hdr+5,"Starfield.exe",14) && hdr[21]==8 && hdr[22]==0 && hdr[23]==1274968;
    }
    template<class T> void bind(T& out,U id,U expected) {
        if(!ok)return;
        U off=0;
        in.seekg(96LL+4LL*id);
        if(!in.read(reinterpret_cast<char*>(&off),4)||off!=expected||off+32>=size){
            note("Address Library mismatch at ID %u",id);
            ok=false; return;
        }
        out=reinterpret_cast<T>(image+off);
    }
    bool map(Game& x) {

        bind(x.handler,937572,0x5fd9b28);
        bind(x.lookup,47401,0x5de3b0);
        bind(x.getAttach,46117,0x586340);
        bind(x.source,945360,0x620fc88);
        bind(x.sourceTable,399392,0x4b26d98);
        bind(x.registerSink,123821,0x22c8e80);
        bind(x.lock,123863,0x22cc3d0);
        bind(x.unlock,35983,0x2c45a0);
        bind(x.release,38742,0x384600);
        bind(x.refTable,413258,0x4b95fb8);
        bind(x.staticTable,411800,0x4b88020);
        bind(x.staticModel,411796,0x4b88438);
        bind(x.movableTable,410416,0x4b77678);
        bind(x.movableModel,410414,0x4b77af0);
        bind(x.contTable,411665,0x4b86600);
        bind(x.contModel,411656,0x4b863c0);
        bind(x.player,922868,0x5f43230);
        bind(x.resolve,35638,0x2b65e0);
        bind(x.activate,102689,0x1a368a0);
        bind(x.getChanged,64118,0xb994d0);
        bind(x.changedSource,838299,0x5977ba8);
        bind(x.changedTable,413803,0x4b98240);
        bind(x.panelTable,436935,0x4c5c348);
        bind(x.panelButtons,86556,0x1480770);
        bind(x.panelPress,86557,0x1480af0);
        bind(x.miscTable,411780,0x4b87a48);
        bind(x.miscModel,411762,0x4b87800);
        return ok;
    }
};
bool loadPlugin(const Load* api) {
    startLog();
    if(!api||api->runtime!=runtime||!api->query||!api->handle){
        note("Unsupported runtime or interface");return false;
    }
    wchar_t buf[32768]{};
    auto count=GetModuleFileNameW(nullptr,buf,32768);
    if(!count||count>=32768)return false;
    auto bin=fs::path(buf);
    if(_wcsicmp(bin.filename().c_str(),L"Starfield.exe"))return false;
    auto dir=bin.parent_path()/L"Data"/L"SFSE"/L"Plugins";
    dataPath=bin.parent_path()/L"Data";
    if(!rules.load(dir/L"GrabPropsSF.ini")){
        note("Missing or invalid GrabPropsSF.ini");return false;
    }
    if(!rules.enabled){note("Disabled in INI");return true;}
    if(rules.oldModels)note("Model= lines from an older INI are ignored. Use ExcludeModel to leave a mesh alone.");
    auto base=reinterpret_cast<Byte*>(GetModuleHandleW(nullptr));
    auto nt=reinterpret_cast<const IMAGE_NT_HEADERS64*>(base+reinterpret_cast<const IMAGE_DOS_HEADER*>(base)->e_lfanew);
    Library lib(base,nt->OptionalHeader.SizeOfImage,dir/L"versionlib-1-16-244-0.bin");
    if(!lib.map(g)){note("Incompatible or missing v5 Address Library");return false;}

    auto messages=static_cast<Messaging*>(api->query(1));
    if(!messages||!messages->version||!messages->subscribe||
       !messages->subscribe(api->handle(),"SFSE",&onMessage)){
        note("Unable to subscribe to SFSE messages");return false;
    }
    note("Steam 1.16.244.0. Waiting for SFSE PostPostDataLoad.");
    return true;
}
}
#ifndef GP_TEST
extern "C" __declspec(dllexport) constinit gp::Info SFSEPlugin_Version={
    1,GP_VERSION_NUMBER,"GrabPropsSF","drvictorvs",0,0,{gp::runtime},0,{0,0}
};
extern "C" __declspec(dllexport) bool SFSEPlugin_Load(const gp::Load* api) noexcept {
    try{return gp::loadPlugin(api);}catch(...){return false;}
}
#endif

