# Grab Statics SF (in development)

A separate plugin that runs beside Grab Props SF. Most set dressing in Starfield is a plain static (STAT) with fixed collision, so Grab Props SF can't reach it. This one makes 398 kinds of static loose, about 106,000 placements in the base game after exclusions: crates, storage bins, pallets, cargo pouches, cardboard and filing boxes, lamps, books, pictures, utility carts and more. `data/statics.tsv` has the full list.

Status: 0.1.0. A test with 12 kinds of object in the Lodge worked in game. The full list and the containers are only tested offline so far.

## What becomes what

- **Items** (353 kinds) are taken with a tap and moved by holding Activate.
- **Crates** (40 kinds) are containers. While one is empty, the quick-look panel's Take button takes the crate itself. A dropped crate is a container again.
- **Utility carts** (5 kinds) are containers that can be dragged but not taken.

Left alone: furniture, shelving, wall fixtures, building kits, signs, parts of assembled objects, and pots and cans that other objects stand in. Placements with a script, link or other role are skipped, as in Grab Props SF: 29,469 in the base game and 9,396 in four official add-ons.

## Meshes

A static's mesh can't move, so each one needs a copy with a movable body. `make.py` builds 363 copies from your own game files. They derive from the game's assets, so they are not in this repository, and there is no download. 36 use the physics of a loose version that the game already has. The others get a box of the object's size.

## Options

`GrabStaticsSF.ini`: `Containers=0` turns crates and carts into plain items (empty them first). `Hanging=0` leaves pictures, dartboards, towels, pouches and lanterns fixed. `LodgeOnly`, `ModBases`, `ModPlacements`, `Debug` and the exclusions work as in Grab Props SF. The log is `GrabStaticsSF.log`.

## Build

1. `python ../tools/scan_props.py <game folder>` and `python tools/scan_meshes.py <game folder> <Mod Organizer folder>`. Put both zips in `scans`.
2. `python make.py` writes the master, the meshes and `src/Catalog.h`. Rows in `data/statics.tsv` are never renumbered, because their IDs are in people's saves.
3. `python check.py` compares every mesh and record with its source.
4. `./build.sh` compiles the DLL and runs the simulated host. The finished mod is in `mod`.
