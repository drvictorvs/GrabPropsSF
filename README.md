# Grab Props SF

An SFSE plugin for Starfield that turns set dressing into real items. **Tap Activate to take, hold Activate to move, tap to release.** Look for the game's normal Take or Steal prompt. On a keyboard the default Activate key is E.

Status: 0.4.0, experimental. Converting, moving and taking objects works in game, and so does taking empty crates. Only the Lodge has been played through so far. The rest is tested offline against the game's files and a simulated host.

Requires [SFSE](https://www.nexusmods.com/starfield/mods/106) and [Address Library for SFSE Plugins](https://www.nexusmods.com/starfield/mods/3256). Built for the Steam version of Starfield 1.16.244. Comes with a small master, `GrabPropsItems.esm`, that defines the items and containers.

## What you can take

679 kinds of object, in two groups.

### Objects the game already lets you push around

281 props on 263 meshes:

| Group | Examples |
|---|---|
| Storage and cleaning | Bins, buckets, cardboard and filing boxes, baskets, brooms, ladders, cones, signs, pillows |
| Kitchen and bar | Microwave, toasters, coffee maker, stovetop, juice mixer, paper towel holder, ice cubes |
| Containers | Canisters, stackable canisters, biohazard boxes, buckets and canisters, open barrels and lids, fuel tanks, cargo containers |
| Medical and lab | IV stand, patient monitors, blood analyzer, sampler, incubator, radiology slides, UV tubes, cart bins and trays |
| Produce | Twelve kinds of packaged fruit and vegetables |
| Luggage and tools | Luggage cases, farming tools, field desk bins |
| Salvage | Cushions, drawers, pouches and computers from makeshift furniture |
| Remains | Alien and human bones and skulls, octopede and terrormorph parts |
| Shattered Space | Cremation urn, groat horn and parts, trash bags, hand truck, utility carts, crates, bins, flood lamp |
| Terran Armada | Robot heads, torsos, arms, hands, legs and feet |

Add-on props use the add-on's own meshes and only appear if you have it. The item file still needs nothing but Starfield.esm.

### Objects that are fixed in the unmodded game

398 kinds, about 106,000 placements in the base game. `data/statics.tsv` has the full list.

- **Items** (353 kinds): pallets, cargo pouches, barrels, cement bags, lamps, flood lamps, books, pictures, towels, trash bags, computers, tools and more.
- **Crates** (40 kinds): storage bins, cardboard and filing boxes, stackable and merchandise crates. They are containers. While one is empty, the quick-look panel's Take button takes the crate itself. A dropped crate is a container again.
- **Utility carts** (5 kinds): containers that can be dragged but not taken.

**These need extra meshes that are not in the release.** A fixed object's mesh can't move, so 384 of the 398 kinds need a copy of it with a movable body. The copies derive from the game's own files, so you have to build them from your installation: see [Meshes for the fixed objects](#meshes-for-the-fixed-objects). Without them those kinds simply stay fixed, and everything else works.

Left alone on purpose: explosive and scripted canisters, anything with destruction data, furniture, shelving, wall fixtures, building kits, machines with a part fixed in place, parts of assembled objects, pots and cans that other objects stand in, ship parts, asteroids, ragdolls and anything bulkier than a large stepladder or sign.

## Install

1. Make a separate manual save.
2. Install the zip from [Releases](https://github.com/drvictorvs/GrabPropsSF/releases) with a mod manager, or extract it into Starfield's folder. When updating, replace all files: the DLL, INI and ESM only work as a matching set. Item IDs never change between versions, so items in a save stay valid.
3. Enable **GrabPropsItems.esm** in the plugin list and launch through SFSE.
4. Enter a new area. Props are converted as an area loads, so a room you are already standing in needs a reload or a visit from outside.

**Keep the mod enabled on any save where you have taken these items.** The ESM defines them. For a clean rollback, disable the mod and load a save from before you used it.

## How it works

The ESM adds items (MISC) and containers (CONT). It has no placed objects, cell edits or overrides. Just before a cell attaches, the plugin points each matching reference at its item or container in memory. Position and ownership stay as they were. Input, HUD and physics are the game's own, including theft and the weight limit for carrying. Heavy props may refuse to be held but can still be taken.

Items have no sale value, and their masses are estimates. Taking or stacking a prop can lose the color or scale of that particular placement. Most fixed objects move as a plain box, so a barrel won't roll, and the light of a lamp stays where it was.

### What it skips

- 44,346 placements in Starfield.esm and 13,188 in Shattered Space, Terran Armada and two other official add-ons (SFBGS003, SFBGS00D). These have a script, link, enable parent, pack-in, ship or workshop role, or something else in the game refers to them.
- Deleted, disabled, destructible and dynamically created references.

Placements that other mods add are converted without a list unless `ModPlacements=0`. The lists can't foresee every script or quest.

## Options

Edit `SFSE/Plugins/GrabPropsSF.ini` and restart the game.

| Setting | Effect |
|---|---|
| `Enabled` | 0 turns the plugin off |
| `ModPlacements` | 0 converts only placements from Starfield.esm |
| `ModBases` | 0 converts only props defined in Starfield.esm |
| `FixedObjects` | 0 leaves the objects alone that are fixed in the unmodded game |
| `Containers` | 0 turns crates and carts into plain items. Empty them first |
| `Hanging` | 0 leaves pictures, dartboards, towels, pouches and lanterns fixed |
| `LodgeOnly` | 1 limits it to the Lodge, for testing |
| `Debug` | 1 logs converted cells and objects |
| `ExcludeCell`, `ExcludeRef`, `ExcludeBase`, `ExcludeModel` | Leave something alone. Repeat as needed, with full in-game hex IDs |

`Model=` lines from versions before 0.4.0 no longer do anything. If you removed some, add an `ExcludeModel` line for each instead.

## Troubleshooting

The log is `Documents/My Games/Starfield/SFSE/GrabPropsSF.log`. A good start ends with `Ready` and lists each add-on as found or not loaded. `Inactive` means the ESM is disabled or its version doesn't match the DLL. If the log stops at `Waiting`, the game did not finish loading its data. `fixed kinds have no mesh` means that the meshes for the fixed objects are not installed.

## Meshes for the fixed objects

You need Python 3.10 or newer, the game, and loose files enabled in `StarfieldCustom.ini`. From a copy of this repository:

1. `python tools/scan_props.py <game folder>` and `python tools/scan_meshes.py <game folder> <Mod Organizer folder>`. Move both zips into a folder named `scans`.
2. `python tools/meshes.py` writes 363 meshes to `dist/Data/meshes/grabpropssf`. Copy that `meshes` folder into the installed mod.
3. `python tests/check_meshes.py` compares every mesh with its source.

36 of them use the physics of a loose version that the game already has. The others get a box of the object's size.

## Build

Each version is built by GitHub Actions (`.github/workflows/build.yml`) and published on the [Releases](https://github.com/drvictorvs/GrabPropsSF/releases) page as a zip holding `Data`. Every push and pull request is built and tested too.

To build it yourself you need Visual Studio 2022 or newer with the C++ x64 tools and Windows SDK (releases use Visual Studio 2026), and Python 3.10 or newer on PATH. There are no other dependencies. Run:

```
build.cmd
```

It generates the ESM and the matching C++ table, compiles the DLL, runs the simulated host in `tests` and copies the results next to the INI, so `dist\Data` holds the complete mod, apart from the meshes above (git ignores the copies). The version is in `src/Version.h`.

- `python tests/verify.py [Starfield.exe versionlib-1-16-244-0.bin]` checks the built files, and the game code if both paths are given. Requires `pefile`.
- `dotnet run --project tests/ReadItems -- build/GrabPropsItems.esm` reads the ESM with Mutagen (.NET 10).
- `python tools/scan_props.py <game folder>`, then `python tools/catalog.py GrabPropsSF-scan.zip`, rebuild the table and exclusion lists of the movable props from the game's data. `python tools/statics.py` does the same for the fixed objects. Existing rows in `data/items.tsv` and `data/statics.tsv` are never renumbered, because their IDs are in people's saves. To add an object, add a name rule to `NEW` in `tools/catalog.py` or `RULES` in `tools/statics_rules.py`.

What was found out about the game is in [StarfieldModdingNotes](https://github.com/drvictorvs/StarfieldModdingNotes).

## License

GPL-3.0 (`LICENSE`).
