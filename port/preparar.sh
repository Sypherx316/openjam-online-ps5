#!/usr/bin/env bash
# Makes the PS5 working copy of the 3.0 engine in WSL and applies parche.py to it.
# The originals are only read. usage: wsl -d Ubuntu -- bash <repo>/port/preparar.sh
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
# Reads the 3.0 engine source from /root/openjam (see docs/BUILDING.md).
from=/root/openjam/rexglue-src
to=/root/openjam-ps5/rexglue-src
stage=/root/openjam-ps5/stage
mkdir -p "$to"
[[ -d $to/thirdparty ]] || cp -r "$from/thirdparty" "$to/thirdparty"
# The console has no iconv: FFmpeg only uses it to convert subtitle text.
sed -i -e "s/#define CONFIG_ICONV 1/#define CONFIG_ICONV 0/" -e "s/#define HAVE_MALLOC_H 1/#define HAVE_MALLOC_H 0/" "$to/thirdparty/FFmpeg/config_linux_x86_64.h"
rm -rf "$stage" && mkdir -p "$stage"
cp -r "$from/src" "$from/include" "$stage/"
python3 -I "$here/parche.py" "$stage"
python3 -I "$here/parche_juego.py"
# Only files whose content differs are written, so unchanged objects are reused.
changed=0 headers=0
while IFS= read -r -d '' file; do
    rel=${file#"$stage"/}
    if ! cmp -s "$file" "$to/$rel"; then
        mkdir -p "$(dirname "$to/$rel")" && cp "$file" "$to/$rel"
        changed=$((changed + 1))
        [[ $rel == *.h ]] && headers=1
    fi
done < <(find "$stage" -type f -print0)
# A changed header must rebuild what includes it: the simplest way is to drop all objects.
(( headers )) && rm -rf /root/openjam-ps5/obj
rm -rf "$stage"

# SDL3's configuration: the Linux one without what the console does not have.
python3 -I - <<'PY'
import pathlib, re
linux = pathlib.Path("/root/openjam/rexglue-src/build/thirdparty/sdl3/include-config-relwithdebinfo/build_config/SDL_build_config.h")
out = pathlib.Path("/root/openjam-ps5/sdl-config/build_config/SDL_build_config.h")
gone = re.compile(r"(HAVE_(DBUS|IBUS|LIBUSB|LIBUDEV|PTHREAD_SETNAME_NP|SIGTIMEDWAIT|LINUX|INOTIFY|GETAUXVAL|MEMFD|ICONV|FCITX|PWD_H|SYS_INOTIFY|O_CLOEXEC|FOPEN64|FSEEKO64|LIBTHAI_H|FRIBIDI_H|LIBTHAI|FRIBIDI|WCSNLEN|WCSLCPY|WCSLCAT|GETRESUID|GETRESGID|PPOLL)|SDL_PROCESS_|"
                  r"SDL_(AUDIO_DRIVER_(ALSA|PIPEWIRE|PULSEAUDIO|SNDIO|OSS|JACK)|VIDEO_DRIVER_(X11|WAYLAND|KMSDRM)|VIDEO_OPENGL|VIDEO_RENDER|"
                  r"JOYSTICK_|HAPTIC_LINUX|CAMERA_DRIVER_(PIPEWIRE|V4L2)|LIBUSB|UDEV|STORAGE_STEAM|USE_IME|LOADSO_DLOPEN|GPU_VULKAN|INPUT_))")
text = "\n".join(line for line in linux.read_text().splitlines()
                 if not ((m := re.match(r"\s*#define\s+(\w+)", line)) and gone.match(m.group(1))))
extra = "\n#define SDL_LOADSO_DUMMY 1\n#define SDL_PROCESS_DUMMY 1\n#define SDL_JOYSTICK_PRIVATE 1\n#define SDL_AUDIO_DRIVER_PRIVATE 1\n#define SDL_PRIVATE_GAMEPAD_DEFINITIONS\n#define SDL_VIDEO_DRIVER_DUMMY 1\n"
at = text.rstrip().rfind("#endif")
text = text[:at] + extra + text[at:] + "\n"
out.parent.mkdir(parents=True, exist_ok=True)
if not out.exists() or out.read_text() != text:
    out.write_text(text)
    import glob, os
    for obj in glob.glob("/root/openjam-ps5/obj/*sdl3*.o"):
        os.remove(obj)
PY
# SDL's empty video driver is the console's only one (the screen is drawn through Vulkan):
# always available, and as large as the display.
video="$to/thirdparty/sdl3/src/video/dummy/SDL_nullvideo.c"
python3 -I - "$video" <<'PY'
import pathlib, re, sys
path = pathlib.Path(sys.argv[1])
text = path.read_text()
new = text.replace("const char *hint = SDL_GetHint(SDL_HINT_VIDEO_DRIVER);\n",
                   "return true;  // PS5\n    const char *hint = SDL_GetHint(SDL_HINT_VIDEO_DRIVER);\n", 1) \
    if "// PS5" not in text else text
new = re.sub(r"mode\.w = 1024;", "mode.w = 3840;", new)
new = re.sub(r"mode\.h = 768;", "mode.h = 2160;", new)
if "return true;  // PS5" not in new or "mode.w = 3840;" not in new:
    raise SystemExit("SDL dummy video: not as expected")
if new != text:
    path.write_text(new)
PY
echo "copy ready: $to ($changed files written)"
