@echo off
setlocal
pushd "%~dp0"
if defined VSCMD_VER goto ready
set "VSROOT="
for /f "usebackq tokens=*" %%v in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSROOT=%%v"
if not defined VSROOT exit /b 1
call "%VSROOT%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
:ready
python make_items.py || exit /b 1
pushd build
set "flags=/nologo /std:c++20 /utf-8 /permissive- /EHsc /MT /O2 /W4 /WX /Zi /Zc:__cplusplus /DNOMINMAX /DWIN32_LEAN_AND_MEAN"
cl %flags% /LD ..\src\GrabPropsSF.cpp /Fe:GrabPropsSF.dll /link /INCREMENTAL:NO /DEBUG:FULL /OPT:REF /OPT:ICF /PDBALTPATH:%%_PDB%% shell32.lib ole32.lib || exit /b 1
cl %flags% ..\tests\Host.cpp /Fe:Host.exe /link /INCREMENTAL:NO shell32.lib ole32.lib || exit /b 1
Host.exe || exit /b 1
Host.exe items || exit /b 1
popd
rem dist\Data now holds the complete mod. Its meshes are in the repository (made by tools\meshes.py).
copy /y build\GrabPropsItems.esm dist\Data\ >nul || exit /b 1
copy /y build\GrabPropsSF.dll dist\Data\SFSE\Plugins\ >nul || exit /b 1
copy /y build\GrabPropsSF.pdb dist\Data\SFSE\Plugins\ >nul || exit /b 1
popd
