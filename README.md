# Grab Props SF

An SFSE plugin for Starfield that turns movable set dressing into real items. **Tap Activate to take, hold Activate to move, tap to release.** Look for the game's normal Take or Steal prompt. On a keyboard the default Activate key is E.

Status: 0.3.0, experimental. Item data, exclusions and the conversion are tested offline against the game's files and a simulated host; most props have not been tried in game yet.

Requires [SFSE](https://www.nexusmods.com/starfield/mods/106) and [Address Library for SFSE Plugins](https://www.nexusmods.com/starfield/mods/3256). Built for the Steam version of Starfield 1.16.244. Comes with a small master, `GrabPropsItems.esm`, that defines the items.

## What you can take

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

Plain statics, such as crates, pallets and lamps that are fixed in the game, are the job of a second plugin in development. See [`statics`](statics/README.md).

Left alone on purpose: explosive and scripted canisters, anything with destruction data, cabinets, toilets and machines with a part fixed in place, ship parts, asteroids, ragdolls and anything bulkier than a large stepladder or sign.

## Install

1. Make a separate manual save.
2. Install the zip from [Releases](https://github.com/drvictorvs/GrabPropsSF/releases) with a mod manager, or extract it into Starfield's folder. When updating, replace all files: the DLL, INI and ESM only work as a matching set. Item IDs never change between versions, so items in a save stay valid.
3. Enable **GrabPropsItems.esm** in the plugin list and launch through SFSE.
4. Enter a new area. Props are converted as an area loads, so a room you are already standing in needs a reload or a visit from outside.

**Keep the mod enabled on any save where you have taken these items.** The ESM defines them. For a clean rollback, disable the mod and load a save from before you used it.

## How it works

The ESM adds MISC items only. It has no placed objects, cell edits or overrides. Just before a cell attaches, the plugin points each matching reference at its item in memory. Position and ownership stay as they were. Input, HUD and physics are the game's own, including theft and the weight limit for carrying. Heavy props may refuse to be held but can still be taken.

Items have no sale value, and their masses are estimates. Containers are loose objects without storage. Taking or stacking a prop can lose the color or scale of that particular placement.

### What it skips

- 14,877 placements in Starfield.esm and 3,861 in Shattered Space, Terran Armada and two other official add-ons (SFBGS003, SFBGS00D). These have a script, link, enable parent, pack-in, ship or workshop role, or something else in the game refers to them.
- Deleted, disabled, destructible and dynamically created references.

Placements that other mods add are converted without a list unless `ModPlacements=0`. The lists can't foresee every script or quest.

## Options

Edit `SFSE/Plugins/GrabPropsSF.ini` and restart the game.

| Setting | Effect |
|---|---|
| `Enabled` | 0 turns the plugin off |
| `ModPlacements` | 0 converts only placements from Starfield.esm |
| `ModBases` | 0 converts only props defined in Starfield.esm |
| `LodgeOnly` | 1 limits it to three objects in the Lodge basement, for testing |
| `Debug` | 1 logs converted cells |
| `ExcludeCell`, `ExcludeRef`, `ExcludeBase`, `ExcludeModel` | Leave something alone. Repeat as needed, with full in-game hex IDs |

Delete a `Model=` line to leave that mesh alone everywhere.

## Troubleshooting

The log is `Documents/My Games/Starfield/SFSE/GrabPropsSF.log`. A good start ends with `Ready` and lists each add-on as found or not loaded. `Inactive` means the ESM is disabled or its version doesn't match the DLL. If the log stops at `Waiting`, the game did not finish loading its data.

## Build

Each version is built by GitHub Actions (`.github/workflows/build.yml`) and published on the [Releases](https://github.com/drvictorvs/GrabPropsSF/releases) page as a zip holding `Data`. Every push and pull request is built and tested too.

To build it yourself you need Visual Studio 2022 or newer with the C++ x64 tools and Windows SDK (releases use Visual Studio 2026), and Python 3.10 or newer on PATH. There are no other dependencies. Run:

```
build.cmd
```

It generates the ESM and the matching C++ table, compiles the DLL, runs the simulated host in `tests` and copies the results next to the INI, so `dist\Data` holds the complete mod (git ignores the copies). The version is in `src/Version.h`.

- `python tests/verify.py [Starfield.exe versionlib-1-16-244-0.bin]` checks the built files, and the game code if both paths are given. Requires `pefile`.
- `dotnet run --project tests/ReadItems -- build/GrabPropsItems.esm` reads the ESM with Mutagen (.NET 10).
- `python tools/scan_props.py <game folder>`, then `python tools/catalog.py GrabPropsSF-scan.zip`, rebuild the item table and exclusion lists from the game's data. Existing rows in `data/items.tsv` are never renumbered, because their IDs are in people's saves. To add a prop, add a name rule to `NEW` in `tools/catalog.py`.

What was found out about the game is in [StarfieldModdingNotes](https://github.com/drvictorvs/StarfieldModdingNotes).

## License

GPL-3.0 (`LICENSE`).
