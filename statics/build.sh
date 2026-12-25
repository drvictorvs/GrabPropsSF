#!/bin/sh
# Compile and test with MinGW-w64 (GCC 13 or newer) and Wine. Run make.py first for the master and the meshes.
set -e
cd "$(dirname "$0")"; mkdir -p build mod/SFSE/Plugins
F="-std=c++20 -O2 -Wall -Wextra -DUNICODE -D_UNICODE -static -static-libgcc -static-libstdc++"
L="-lshell32 -lole32 -luuid"
x86_64-w64-mingw32-g++-posix $F tests/Host.cpp -o build/Host.exe $L
x86_64-w64-mingw32-g++-posix $F -shared src/GrabStaticsSF.cpp -o mod/SFSE/Plugins/GrabStaticsSF.dll -s $L
cd build; ${WINE:-wine} Host.exe; ${WINE:-wine} Host.exe items
