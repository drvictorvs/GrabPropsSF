# Statics test

An experiment, not part of a release: can plain statics (STAT) become items the way movable statics (MSTT) do?

It converts 12 objects in the Lodge. Ten get a copy of their mesh with a movable box in place of the fixed collision. Two keep the game's mesh, which can already move, and serve as a control. `make_test.py` builds the item master, the C++ table and the meshes from a `tools/scan_meshes.py` archive. The meshes are derived from the game's files, so they are not in this repository. The scripts keep the folder paths of the machine they were written on.
