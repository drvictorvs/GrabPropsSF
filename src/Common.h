#include "Rules.h"
#include "Version.h"
#include <windows.h>
#include <shlobj.h>
#include <cstdio>
#include <cstring>
#include <array>
#include <string>
#include <unordered_map>
#include <cstddef>
#include <limits>
#include <mutex>
#include <cstdarg>
#include <utility>

namespace gp {
namespace fs=std::filesystem;
constexpr U runtime=0x01100F40; // Starfield Steam 1.16.244.0
struct Info {
    U format,version;
    char name[256],author[256];
    U independence,layouts,compatible[16],minimum,reserved[2];
};
static_assert(sizeof(Info)==0x25C);
struct Load {
    U sfse,runtime,revision;
    void* (*query)(U);
    U (*handle)();
    const void* (*plugin)(const char*);
};

using Byte=std::byte;
using Ptr=std::uintptr_t;
using U8=std::uint8_t;
using Obj=void*;
static_assert(sizeof(Obj)==8);

Rules rules;
fs::path logPath,dataPath;
std::mutex writer;
void note(const char* fmt,...) noexcept {
    if(logPath.empty())return;
    std::lock_guard guard(writer);
    FILE* fd=nullptr;
    if(_wfopen_s(&fd,logPath.c_str(),L"ab") || !fd)return;
    SYSTEMTIME t{}; GetLocalTime(&t);
    fprintf(fd,"[%02u:%02u:%02u] ",unsigned(t.wHour),unsigned(t.wMinute),unsigned(t.wSecond));
    va_list a; va_start(a,fmt); vfprintf(fd,fmt,a); va_end(a);
    fputs("\r\n",fd);fclose(fd);
}
void startLog() {
    PWSTR docs=nullptr;
    if(SUCCEEDED(SHGetKnownFolderPath(FOLDERID_Documents,0,nullptr,&docs))) {
        auto dir=fs::path(docs)/L"My Games"/L"Starfield"/L"SFSE";
        CoTaskMemFree(docs);
        std::error_code error;fs::create_directories(dir,error);
        if(!error)logPath=dir/L"GrabPropsSF.log";
    }
    note("GrabPropsSF " GP_VERSION " | new session");
}
template<class T> T read(const void* p,size_t off) noexcept {
    T v; memcpy(&v,static_cast<const Byte*>(p)+off,sizeof(v));return v;
}
template<class T> void put(Obj p,size_t off,const T& v) noexcept {
    memcpy(static_cast<Byte*>(p)+off,&v,sizeof(v));
}

}
