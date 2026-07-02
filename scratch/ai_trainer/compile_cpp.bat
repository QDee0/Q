@echo off
echo Compiling inference.cpp...

where g++ >nul 2>nul
if %ERRORLEVEL% equ 0 (
    g++ -O3 -std=c++17 inference.cpp -o inference.exe
    if %ERRORLEVEL% equ 0 (
        echo Compilation successful with g++!
        exit /b 0
    ) else (
        echo Compilation failed with g++!
        exit /b 1
    )
)

where cl >nul 2>nul
if %ERRORLEVEL% equ 0 (
    cl /EHsc /O2 inference.cpp /Feinference.exe
    if %ERRORLEVEL% equ 0 (
        echo Compilation successful with cl!
        exit /b 0
    ) else (
        echo Compilation failed with cl!
        exit /b 1
    )
)

echo Error: Neither g++ nor cl (MSVC compiler) was found in PATH.
exit /b 1
