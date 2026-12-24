@echo off
rem Starts the port with the MSYS2 clang64 runtime DLLs on PATH.
cd /d "%~dp0"
set "PATH=C:\msys64\clang64\bin;%PATH%"
start "" out\psg1.exe game\SLPM_623.62
