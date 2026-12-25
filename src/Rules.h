#pragma once
#include <algorithm>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <filesystem>
#include <string>
#include <string_view>
#include <unordered_set>

namespace gp {
using U=std::uint32_t;
inline std::string clean(std::string_view in) {
    auto begin=in.find_first_not_of(" \r\n\t");
    if (begin==in.npos) return {};
    auto end=in.find_last_not_of(" \r\n\t");
    std::string out(in.substr(begin,end-begin+1));
    for (char& c:out) {
        if (c>='A' && c<='Z') c=char(c-'A'+'a');
        if (c=='/') c='\\';
    }
    return out;
}
inline std::string modelKey(std::string_view in) {
    auto s=clean(in);
    for(auto prefix:{"data\\","meshes\\"}) if(s.starts_with(prefix)) s.erase(0,std::char_traits<char>::length(prefix));
    return s;
}
struct Rules {
    bool enabled=true,debug=true;
    bool modBases=true, modPlacements=true, lodgeOnly=false, containers=true, hanging=true, fixedObjects=true, oldModels=false;
    std::unordered_set<std::string> deny;
    std::unordered_set<U> excludeBase,excludeRef,excludeCell;
    bool load(const std::filesystem::path& file) {
        std::ifstream in(file);
        if (!in) return false;
        std::string line;
        while(std::getline(in,line)) {
            if(line.starts_with("\xEF\xBB\xBF"))line.erase(0,3);
            auto s=clean(line.substr(0,line.find(';')));
            if(s.empty()||s.front()=='#'||s.front()=='[')continue;
            auto i=s.find('=');
            if(i==s.npos)return false;
            auto key=clean(s.substr(0,i)), v=clean(s.substr(i+1));
            if(key=="enabled"||key=="debug") {
                if(v!="0"&&v!="1")return false;
                (key=="enabled"?enabled:debug)=v=="1";
            } else if(key=="modbases"||key=="modplacements"||key=="lodgeonly"||key=="containers"||key=="hanging"||key=="fixedobjects") {
                if(v!="0"&&v!="1")return false;
                (key=="modbases"?modBases:key=="modplacements"?modPlacements:key=="containers"?containers:key=="hanging"?hanging:key=="fixedobjects"?fixedObjects:lodgeOnly)=v=="1";
            } else if(key=="excludemodel") {
                auto m=modelKey(v);
                if(!m.ends_with(".nif")||m.find('*')!=m.npos)return false;
                deny.insert(m);
            } else if(key=="model") {
                oldModels=true; // the list of meshes to convert, up to 0.3.0
            } else if (key=="excludecell"||key=="excludebase"||key=="excluderef") {
                if(v.starts_with("0x"))v.erase(0,2);
                U id{};
                auto r=std::from_chars(v.data(),v.data()+v.size(),id,16);
                if(r.ec!=std::errc{} || r.ptr!=v.data()+v.size()||v.size()>8||!id)return false;
                (key=="excludecell"?excludeCell:key=="excludebase"?excludeBase:excludeRef).insert(id);
            } else return false;
        }
        return in.eof();
    }
    bool accepts(U ref,U base,const std::string& path) const {
        return enabled&&ref&&base&&!excludeRef.contains(ref)&&!excludeBase.contains(base)&&!deny.contains(path);
    }
};
}
