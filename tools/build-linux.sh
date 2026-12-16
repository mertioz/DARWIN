#!/usr/bin/env bash
# Reproducible x86-64 Linux toolchain. Never flashes or connects to a device.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "$(uname -sm)" == "Linux x86_64" ]] || { echo "Use a Linux x86-64 host" >&2; exit 1; }
top="$PWD/.tools/linux"
mkdir -p "$top"
install_tool() {
    local url="$1" digest="$2" dest="$top/$3" strip="$4"
    if [[ -f "$dest/.installed" && "$(<"$dest/.installed")" == "$digest" ]]; then return; fi
    local archive="$top/${url##*/}"
    curl -fsSL --retry 3 "$url" -o "$archive"
    printf '%s  %s\n' "$digest" "$archive" | sha256sum --check -
    mkdir -p "$dest"
    tar -xf "$archive" --strip-components="$strip" -C "$dest"
    printf '%s\n' "$digest" > "$dest/.installed"
}
release='https://github.com/raspberrypi/pico-sdk-tools/releases/download/v2.3.1-0'
install_tool "$release/pico-sdk-tools-2.3.1-x86_64-lin.tar.gz" 39758f147a8e615f8c77586ce3c85a25c6728910a86612eea184fc86eb606992 tools 0
install_tool "$release/picotool-2.3.1-x86_64-lin.tar.gz" 878a1a1e7d8336b8be60300c7218f366d9790c0d3a211b181d6d172e80b1248e pico 0
install_tool "$release/picotool-2.3.1-aarch64-lin.tar.gz" 8cce5579c92e77c0439f34d4f49d37b1dc7d1e7c455233398f2e7b49599f67aa pi-tool 0
mkdir -p .tools/pi-tool/picotool
install -m 0755 "$top/pi-tool/picotool/picotool" .tools/pi-tool/picotool/picotool
install_tool 'https://developer.arm.com/-/media/Files/downloads/gnu/14.3.rel1/binrel/arm-gnu-toolchain-14.3.rel1-x86_64-arm-none-eabi.tar.xz' 8f6903f8ceb084d9227b9ef991490413014d991874a1e34074443c2a72b14dbd arm 1
export PICO_SDK_PATH="$PWD/.tools/pico-sdk"
export PICO_TOOLCHAIN_PATH="$top/arm"
export PATH="$top/arm/bin:$top/pico/picotool:$PATH"
export SOURCE_DATE_EPOCH=1797422400
if [[ ! -d "$PICO_SDK_PATH/.git" ]]; then
    git clone --depth 1 --branch 2.3.1 https://github.com/raspberrypi/pico-sdk.git "$PICO_SDK_PATH"
fi
[[ "$(git -C "$PICO_SDK_PATH" rev-parse HEAD)" == 079c6f39023649b154152db30f1d781e884879bc ]]
git -C "$PICO_SDK_PATH" submodule update --init --depth 1 lib/tinyusb lib/cyw43-driver
cmake -S . -B build/pico -G Ninja -DCMAKE_BUILD_TYPE=Release -DPICO_BOARD=pico2_w -DDW_TRIAL=OFF \
    "-Dpicotool_DIR=$top/pico/picotool" "-Dpioasm_DIR=$top/tools/pioasm"
cmake --build build/pico --parallel 4
arm-none-eabi-size build/pico/darwin.elf
test -s build/pico/darwin.uf2
test "$(stat -c %s build/pico/darwin.bin)" -le 524288
sha256sum build/pico/darwin.{bin,uf2}
