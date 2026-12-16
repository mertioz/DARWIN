param([switch]$Sanitize)
$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PATH="$PWD\.tools\llvm\llvm-mingw-20261215-ucrt-x86_64\bin;$env:PATH"
New-Item -ItemType Directory -Force build/host | Out-Null
$options=@('-Icore','-Itests/mock','-Ifirmware','-std=c11','-Wall','-Wextra','-Werror','-Wpedantic','-fno-strict-aliasing','-O3')
if ($Sanitize) { $options+=@('-O1','-g','-fno-omit-frame-pointer','-fsanitize=address,undefined','-fno-sanitize-recover=all') }
$source=(Get-ChildItem core/*.c).FullName
clang @options @source firmware/storage.c tests/test_storage.c -o build/host/test_storage.exe
if ($LASTEXITCODE -ne 0) { throw 'Compilation failed' }
& .\build\host\test_storage.exe
if ($LASTEXITCODE -ne 0) { throw 'Flash test failed' }
