using Mutagen.Bethesda;
using Mutagen.Bethesda.Plugins;
using Mutagen.Bethesda.Plugins.Records;
using Mutagen.Bethesda.Starfield;
using Mutagen.Bethesda.Plugins.Binary.Translations;
var master=ModKey.FromFileName("Starfield.esm");
var path=Path.GetFullPath(args[0]);
var plugin=ModKey.FromFileName(Path.GetFileName(path));
var builder=StarfieldMod.Create(StarfieldRelease.Starfield).FromPath(new ModPath(plugin,path)).WithKnownMasters(new KeyedMasterStyle(master,MasterStyle.Full));
using var mod=builder.Construct();
Console.WriteLine($"Reading {mod.ModKey} - {mod.ModHeader.Flags} {mod.ModHeader.Stats.NumRecords} entries");
var objects=mod.EnumerateMajorRecords().ToList();
var items=objects.OfType<IMiscItemGetter>().ToDictionary(x=>x.FormKey);
var containers=objects.OfType<IContainerGetter>().ToDictionary(x=>x.FormKey);
if(items.Count==0||objects.Count!=items.Count+containers.Count) throw new Exception("Unexpected scope");
var meshes=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
for(uint id=0x800;id<0x800+objects.Count;id++){
    var key=new FormKey(plugin,id);
    if(containers.TryGetValue(key,out var box)){
        if(box.IsDeleted||box.Name==null||box.Model==null||(box.Items?.Count??0)!=0) throw new Exception($"Invalid container {key}");
        meshes.Add(box.Model.File?.ToString() ?? throw new Exception("Missing mesh"));
        continue;
    }
    var item=items[key];
    if(item.IsDeleted||item.Weight<=0||item.Value!=0||item.Name==null||item.Model==null||item.Keywords==null||
       !item.Keywords.Any(k=>k.FormKey==new FormKey(master,0x65bc))) throw new Exception($"Invalid item {key}");
    meshes.Add(item.Model.File?.ToString() ?? throw new Exception("Missing mesh"));
    if(id<0x803) Console.WriteLine($"{item.FormKey} {item.Name} {item.Model.File} {item.Weight}");
}
Console.WriteLine($"{items.Count} new MISC forms, {containers.Count} new CONT forms, {meshes.Count} meshes. No overrides or other records.");

