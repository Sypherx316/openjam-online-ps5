#!/usr/bin/env bash
# Links the objects compilar.py made into the console executable, or lists what is still missing.
# SPDX-License-Identifier: GPL-3.0-or-later (link recipe of tools/build-radv-title.sh)
# usage: wsl -d Ubuntu -- bash <repo>/port/enlazar.sh
set -euo pipefail

root=/root/ps5gfx/PS5_Vulkan
sdk_root="$root/.deps/native/ps5-payload-sdk"
native="$root/tooling/native"
work=/root/openjam-ps5/link
export PS5_CLANG=/usr/bin/clang-21
cc() { PS5_PAYLOAD_SDK="$sdk_root" sh "$root/tooling/prospero-clang18" "$@"; }

mkdir -p "$work"
cc -std=c++20 -O2 -fno-exceptions -fno-rtti -c "$native/app_crt.cpp" -o "$work/app_crt.o"
cc -std=c++20 -O2 -fno-exceptions -fno-rtti -c "$native/app_cpp_runtime.cpp" -o "$work/app_cpp_runtime.o"
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cc -std=c++23 -O2 -fexceptions -fcxx-exceptions -frtti -c "$here/boot/ps5_boot.cpp" -o "$work/ps5_boot.o"
radv="$root/.deps/native/radv/lib/libvulkan_radeon.ps5.a"

# The Linux libraries replace operator new for their own allocator; the console keeps app_cpp_runtime's.
objects=()
for object in /root/openjam-ps5/obj/*.o; do
    [[ $object == *rexglue_host_alloc_stub* ]] || objects+=("$object")
done

# AGC comes from system modules; these host-link stubs only name the imports (build-radv-title.sh).
stub() {
    cc -std=c11 -O2 -fPIC -c "$root/vendor/ps5/sdk/stubs/$2" -o "$work/$1_stub.o"
    "$sdk_root/bin/prospero-lld" --shared -soname "$1.prx" -o "$work/$1.so" "$work/$1_stub.o"
}
stub libSceAgc agc_canary_link_stub.c
stub libSceAgcDriver agc_driver_canary_link_stub.c
agc=("$work/libSceAgc.so" "$work/libSceAgcDriver.so")
# Voice input: the SDK has no library either.
cc -std=c11 -O2 -fPIC -c "$here/boot/audioin_stub.c" -o "$work/audioin_stub.o"
"$sdk_root/bin/prospero-lld" --shared -soname libSceAudioIn.sprx -o "$work/libSceAudioIn.so" "$work/audioin_stub.o"
agc+=("$work/libSceAudioIn.so")
# SDL's own libm exports three names; a title may not export anything.
printf '{\n    local:\n        __kernel_*;\n        __wrap_*;\n};\n' > "$work/local.map"
source "$root/tools/radv-link.sh"
radv_link_recipe "$root" "$sdk_root" "$radv"
status=0
"$sdk_root/bin/prospero-lld" "${radv_linker_script[@]}" --eh-frame-hdr "${radv_link_flags[@]}" \
    --version-script "$native/app-symbols.map" --version-script "$work/local.map" --exclude-libs=ALL --error-limit=0 --wrap=main --wrap=getcwd --wrap=readlink --wrap=stat --wrap=lstat --wrap=exit --wrap=pathconf --wrap=isatty --wrap=fork --wrap=setsid --wrap=link --wrap=mkstemp --wrap=execv --wrap=pipe --wrap=fcntl --wrap=getaddrinfo --wrap=freeaddrinfo --wrap=ps5_getaddrinfo --wrap=ps5_freeaddrinfo --wrap=__cxa_atexit --wrap=__cxa_thread_atexit ${ALLOW_DUPLICATES:+--allow-multiple-definition} \
    -e _start -o "$work/llvm-pie.elf" \
    "$work/app_crt.o" "$work/app_cpp_runtime.o" "$work/ps5_boot.o" "${objects[@]}" "${agc[@]}" \
    "$sdk_root/target/lib/libc++experimental.a" "${radv_link_inputs[@]}" \
    --as-needed "$sdk_root"/target/lib/*.so 2> "$work/errors.txt" || status=$?

echo "link status $status with ${#objects[@]} objects"
echo "undefined: $(grep -c 'undefined symbol' "$work/errors.txt" || true)," \
     "duplicated: $(grep -c 'duplicate symbol' "$work/errors.txt" || true)"
grep -oP '(undefined|duplicate) symbol: \K.*' "$work/errors.txt" | c++filt > "$work/symbols.txt" || true
# Summary by first word, to see which library or group each missing name belongs to.
sed -E 's/^(vtable for |typeinfo for )//; s/^([A-Za-z_]+)(::|_).*/\1/; s/\(.*//' "$work/symbols.txt" |
    sort | uniq -c | sort -rn | head -40
grep -v 'undefined symbol\|duplicate symbol\|^>>>' "$work/errors.txt" | head -10 || true

# Package the executable as a title folder (no game files in it).
if (( status == 0 )) && [[ -z ${ALLOW_DUPLICATES:-} ]]; then
    tool="$root/build/host/ps5-native-tool"
    app=/root/openjam-ps5/PPSA99101
    mkdir -p "$app/sce_sys" "$app/sce_module"
    "$tool" link --in "$work/llvm-pie.elf" --out "$work/eboot.elf" --stub-dir "$sdk_root/target/lib" \
        --stub "${agc[0]}" --stub "${agc[1]}" --stub "${agc[2]}" \
        --module-sdk 0x02000009 --companion-sdk 0x08050001 --file-name eboot.elf
    "$tool" self --sign --in "$work/eboot.elf" --out "$app/eboot.bin" --magic 0x1D3D154F
    sed -e 's/99014/99101/g' -e 's/PS5VKRADV0000001/OPENJAMONLINE001/' -e 's/PS5 Vulkan RADV/OpenJam Online/' \
        "$root/sce_sys/param-radv.json" > "$app/sce_sys/param.json"
    cp "$root/sce_sys/icon0.png" "$app/sce_sys/icon0.png"
    cp "$root/runtime/libc.prx" "$app/sce_module/libc.prx"
    "$tool" self --inspect --file "$app/eboot.bin" > /dev/null
    ls -l "$app/eboot.bin"
fi
