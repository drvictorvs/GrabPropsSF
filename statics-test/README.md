# Statics test (experiment)

Makes plain statics (STAT) in the Lodge loose, as items or as containers. Not part of a release.

- Test 1: 12 statics become items (MISC) with the game's box physics.
- Test 2: adds a produce bag, a water container, a utility cart and four kinds of crate.
  - The cart (MSTT with a fixed body) becomes a container that can be dragged. Its mesh gets one body, taken from the game's own movable cart.
  - The crates become containers (CONT). While a crate is empty, the plugin turns the panel's Take button back on, and pressing it takes the crate as an item. A dropped crate becomes a container again. See `src/Containers.inl`.

`make_test.py` builds the master, the C++ table and the meshes from scans of an installed game. The meshes derive from the game's files, so they are not included here. `check.py` checks them. Both use fixed paths from the machine they were written on.
