$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$base = (New-Item .tools -ItemType Directory -Force).FullName
function Expand-VerifiedTool([string]$url,[string]$digest,[string]$target) {
    $out = Join-Path $base $target
    $archive = Join-Path $base ($url.Split('/')[-1])
    $probe = @{
        'arm'='bin/arm-none-eabi-gcc.exe'
        'llvm'='llvm-mingw-20261215-ucrt-x86_64/bin/clang.exe'
        'pi-tool'='picotool/picotool'
        'picotool'='picotool/picotool.exe'
        'pioasm'='pioasm/pioasm.exe'
    }
    if ((Test-Path -LiteralPath "$out/.installed") -and (Get-Content "$out/.installed" -First 1) -eq $digest -and
        (Test-Path -LiteralPath (Join-Path $out $probe[$target]))) {
        Write-Output "OK $target"
        return
    }
    if (!(Test-Path -LiteralPath $archive) -or ((Get-FileHash $archive).Hash -ne $digest)) {
        curl.exe -fLsS --retry 4 --connect-timeout 15 --limit-rate 12M -o $archive $url
        if ($LASTEXITCODE -ne 0) { throw "Echec du telechargement $url" }
    }
    if ((Get-FileHash $archive).Hash -ne $digest) { throw "SHA-256 incorrect $url" }
    New-Item $out -ItemType Directory -Force | Out-Null
    tar.exe -xf $archive -C $out
    if ($LASTEXITCODE -ne 0) { throw "Erreur extraction $url" }
    Set-Content -Path "$out/.installed" -Value $digest
    Write-Output "OK $target"
}
$release = 'https://github.com/raspberrypi/pico-sdk-tools/releases/download/v2.3.1-0'
Expand-VerifiedTool "$release/picotool-2.3.1-aarch64-lin.tar.gz" '8cce5579c92e77c0439f34d4f49d37b1dc7d1e7c455233398f2e7b49599f67aa' 'pi-tool'
Expand-VerifiedTool "$release/picotool-2.3.1-x64-win.zip" '68730be0813f8f35be2cca147cf7f1572662d5dcf0f5ba468e02a6dd9e85db2b' 'picotool'
Expand-VerifiedTool "$release/pico-sdk-tools-2.3.1-x64-win.zip" 'c5d18dae371eb088da61a038ccf56a23fbd19171a319461efebeae1646c06ade' 'pioasm'
if (!(Test-Path "$base/pico-sdk/.git")) {
    git clone --depth 1 --branch 2.3.1 https://github.com/raspberrypi/pico-sdk.git .tools/pico-sdk
}
if ((git -C .tools/pico-sdk rev-parse HEAD) -ne '079c6f39023649b154152db30f1d781e884879bc') { throw 'SDK inattendu' }
git -C .tools/pico-sdk submodule update --init --depth 1 lib/tinyusb lib/cyw43-driver
if ($LASTEXITCODE -ne 0) { throw 'Pilotes indisponibles' }
if (!(Test-Path "$base/venv/Scripts/python.exe")) { python -m venv .tools/venv }
& "$base/venv/Scripts/python.exe" -m pip install --disable-pip-version-check cmake==3.31.6 ninja==1.11.1.4
if ($LASTEXITCODE -ne 0) { throw 'CMake/Ninja indisponibles' }
Expand-VerifiedTool 'https://developer.arm.com/-/media/Files/downloads/gnu/14.3.rel1/binrel/arm-gnu-toolchain-14.3.rel1-mingw-w64-x86_64-arm-none-eabi.zip' '864c0c8815857d68a1bbba2e5e2782255bb922845c71c97636004a3d74f60986' 'arm'
Expand-VerifiedTool 'https://github.com/mstorsjo/llvm-mingw/releases/download/20261215/llvm-mingw-20261215-ucrt-x86_64.zip' '3a8a99a53ba23f48e8f9c41214e3170a97aeb1b0b7d9dd2eb4e2c514669a2797' 'llvm'
