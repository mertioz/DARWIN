param([switch]$Sanitize)
$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PATH="$PWD\.tools\llvm\llvm-mingw-20261215-ucrt-x86_64\bin;$env:PATH"
New-Item -ItemType Directory -Force build/host | Out-Null
$options=@('-Icore','-std=c11','-Wall','-Wextra','-Werror','-Wpedantic','-fno-strict-aliasing','-O3')
if ($Sanitize) { $options+=@('-O1','-g','-fno-omit-frame-pointer','-fsanitize=address,undefined','-fno-sanitize-recover=all') }
$source=(Get-ChildItem core/*.c).FullName
clang @options @source tests/test_core.c -o build/host/test_core.exe
if ($LASTEXITCODE -ne 0) { throw 'Compilation failed' }
& .\build\host\test_core.exe
if ($LASTEXITCODE -ne 0) { throw 'Core tests failed' }
if ((Test-Path tools/lab.c) -and !$Sanitize) {
    clang @options @source tools/lab.c -o build/host/lab.exe
    if ($LASTEXITCODE -ne 0) { throw 'Lab compilation failed' }
}
