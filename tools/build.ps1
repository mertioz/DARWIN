param([switch]$Trial,[switch]$V2)
$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PICO_SDK_PATH="$PWD\.tools\pico-sdk"
$env:PICO_TOOLCHAIN_PATH="$PWD\.tools\arm"
$env:SOURCE_DATE_EPOCH='1797422400'
$env:PATH="$PWD\.tools\venv\Scripts;$PWD\.tools\arm\bin;$PWD\.tools\picotool\picotool;$env:PATH"
$out=if ($Trial) {'build/trial'} else {'build/pico'}
$mode=if ($Trial) {'ON'} else {'OFF'}
$version=if ($V2) {'ON'} else {'OFF'}
if ($V2) { $out+='-v2' }
cmake -S . -B $out -G Ninja -DCMAKE_BUILD_TYPE=Release -DPICO_BOARD=pico2_w "-DDW_V2=$version" "-DDW_TRIAL=$mode" "-Dpicotool_DIR=$PWD/.tools/picotool/picotool" "-Dpioasm_DIR=$PWD/.tools/pioasm/pioasm"
if ($LASTEXITCODE -ne 0) { throw 'CMake' }
cmake --build $out --parallel 6
if ($LASTEXITCODE -ne 0) { throw 'Compilation' }
arm-none-eabi-size "$out/darwin.elf"
if ((Get-Item "$out/darwin.bin").Length -gt 524288) { throw 'Flash limit' }
Get-FileHash "$out/darwin.bin"
