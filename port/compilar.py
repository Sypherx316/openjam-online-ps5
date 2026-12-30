"""Compiles engine, third-party libraries and game for the PS5 by repeating the Linux build.

The compile commands come from the Linux build's build.ninja, so every file gets the same
defines and include paths; only the compiler, the flags that differ and the source tree change.

usage (in WSL): python3 -I compilar.py [name filter]
The full messages are left in /root/openjam-ps5/errors.txt. Objects are reused while newer than
their source; preparar.sh drops them all when a header changes.
"""
import collections
import concurrent.futures
import os
import pathlib
import re
import shlex
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path("/root/ps5gfx/PS5_Vulkan")
SDK = ROOT / ".deps/native/ps5-payload-sdk"
LINUX = "/root/openjam/rexglue-src"  # read only
PS5 = "/root/openjam-ps5/rexglue-src"  # patched copy
GAME = "/root/openjam/openjam"  # the 3.0 port and its recompiled code, read only
OVERLAY = pathlib.Path("/root/openjam-ps5/game/src")  # game files changed by parche_juego.py
OBJ = pathlib.Path("/root/openjam-ps5/obj")
ENV = dict(os.environ, PS5_PAYLOAD_SDK=str(SDK), PS5_CLANG="/usr/bin/clang-21")

# Left out: code generation tools, tests, profiler, the Steam bridge.
SKIP = re.compile(r"/thirdparty/(catch2|tracy)/|/src/(codegen|rexglue)/|/tests?/|mod-test|"
                  r"cmake_pch|/wayland-generated-protocols/|/sdl3/src/(core/linux|video/x11|video/wayland)/|/sdl3/src/core/unix/SDL_gtk\.c$|/steam_bridge\.cpp$")
CXX = ["-fexceptions", "-fcxx-exceptions", "-frtti", "-fexperimental-library",
       "-include", str(HERE / "compat/ps5_atomic_ref.h")]


def remap(path):
    """The patched copy stands for the Linux tree, except for what its build generated."""
    if "thirdparty/sdl3/include-config-relwithdebinfo" in path:
        return "/root/openjam-ps5/sdl-config" + path.split("include-config-relwithdebinfo", 1)[1]
    if path.startswith(tuple(f"{LINUX}/{d}" for d in ("src", "include", "thirdparty"))):
        return PS5 + path[len(LINUX):]
    if path.startswith(f"{GAME}/src/") and (OVERLAY / path.rsplit("/", 1)[1]).is_file():
        return str(OVERLAY / path.rsplit("/", 1)[1])
    return path


def commands():
    seen = {}
    for build in (LINUX + "/build", GAME + "/build"):
        out = subprocess.run(["ninja", "-C", build, "-t", "commands"], capture_output=True,
                             text=True, check=True).stdout
        for line in out.splitlines():
            if " -c " not in line:
                continue
            args = shlex.split(line)
            source = args[args.index("-c") + 1]
            target = args[args.index("-o") + 1]
            if not SKIP.search(source):
                seen[os.path.join(build, target)] = (source, args[1:])
    # Our SDL3 drivers, built like SDL's own audio core.
    like = next(v for v in seen.values() if v[0].endswith("/sdl3/src/audio/SDL_audio.c"))
    empty = pathlib.Path(PS5) / "thirdparty/sdl3/src"
    for extra in (*sorted((HERE / "sdl").glob("*.c")), *sorted(empty.glob("loadso/dummy/*.c")),
                  *sorted(empty.glob("process/dummy/*.c"))):
        args = [str(extra) if a == like[0] else a for a in like[1]]
        seen[f"sdl3_{extra.stem}.o"] = (str(extra), args)
    return seen


def translate(source, args):
    cpp = not source.endswith(".c")
    flags = []
    skip_next = False
    for i, arg in enumerate(args):
        if skip_next:
            skip_next = False
        elif arg in ("-c", "-o", "-MF", "-MT", "-MQ", "-Xclang"):
            skip_next = True
        elif arg in ("-I", "-isystem", "-include", "-idirafter"):
            value = args[i + 1]
            skip_next = True
            if "cmake_pch" not in value:
                flags += [arg, remap(value)]
        elif arg.startswith("-I"):
            if arg[2:] != GAME.replace("openjam/openjam", "openjam/sdk/include"):
                flags.append("-I" + remap(arg[2:]))
        elif re.match(r"-f(color|diagnostics-color)|-(W|g|M|f(PIC|PIE)$|mcmodel|march|mtune|pthread)", arg):
            continue
        elif arg.startswith("-D"):
            if not re.match(r"-D(TRACY|REXGLUE_ENABLE_PROFILING|REX_PHYSICAL_OFFSET_IN_CODE|SPDLOG_FWRITE_UNLOCKED)", arg):
                flags.append(arg)
        else:
            flags.append(arg)
    flags += ["-w", "-DREX_PHYSICAL_OFFSET_IN_CODE=1", "-I", str(HERE / "compat"),
              # The game's build uses the installed SDK headers: the patched ones come first.
              "-I", PS5 + "/include", "-I", PS5 + "/thirdparty/tomlplusplus/include",
              "-idirafter", "/root/openjam/sdk/include"]
    # FFmpeg picks its configuration by system name: the console takes the Linux x86-64 one.
    if "/thirdparty/FFmpeg/" in source:
        flags.append("-D__gnu_linux__")
    if source.startswith(f"{GAME}/src/"):
        flags += ["-iquote", f"{GAME}/src"]  # headers next to a patched copy
    return flags + (CXX if cpp else [])


def build(item):
    target, (source, args) = item
    source_path = remap(source)
    out = OBJ / re.sub(r"[^\w.-]+", "_", target.replace("/root/openjam/", ""))
    cmd = ["sh", str(ROOT / "tooling/prospero-clang18"), *translate(source, args),
           "-c", source_path, "-o", str(out)]
    record = out.with_suffix(".cmd")
    changed = os.path.getmtime(source_path)
    if source.startswith(f"{GAME}/src/"):
        # A game header that changes a structure has to rebuild every file that may include it: an old
        # object next to new ones corrupts memory (30 Dec, the voice screen closed the game).
        headers = [*pathlib.Path(GAME, "src").glob("*.h"), *OVERLAY.glob("*.h")]
        changed = max([changed, *(h.stat().st_mtime for h in headers)])
    if (out.exists() and out.stat().st_mtime > changed
            and record.exists() and record.read_text() == shlex.join(cmd)):
        return source_path, 0, ""
    run = subprocess.run(cmd, capture_output=True, text=True, env=ENV, cwd="/tmp")
    if not run.returncode:
        record.write_text(shlex.join(cmd))
    return source_path, run.returncode, run.stderr


def group(path):
    match = re.search(r"(thirdparty/[^/]+|generated|openjam/(?:src|minimal)|src/[^/]+)", path)
    return match.group(1) if match else "other"


OBJ.mkdir(parents=True, exist_ok=True)
wanted = sys.argv[1] if len(sys.argv) > 1 else ""
items = [item for item in commands().items() if wanted in item[1][0]]
total, failed = collections.Counter(), collections.Counter()
kinds = collections.defaultdict(set)
log = []
with concurrent.futures.ThreadPoolExecutor(min(12, os.cpu_count())) as pool:
    for source, code, err in pool.map(build, items):
        total[group(source)] += 1
        if not code:
            continue
        failed[group(source)] += 1
        log.append(f"######## {source}\n{err}")
        for line in err.splitlines():
            match = re.search(r"^(?:(.*?):(\d+):\d+: )?(?:.*?)(?:fatal )?error: (.*)$", line)
            if match:
                where = (match.group(1) or "?").replace("/root/openjam-ps5/", "")
                kinds[f"{where}:{match.group(2)}: {match.group(3)[:140]}"].add(source)
pathlib.Path("/root/openjam-ps5/errors.txt").write_text("\n".join(log))
print(f"files: {sum(total.values())}; failing: {sum(failed.values())}")
for name in sorted(total):
    print(f"  {name}: {total[name] - failed[name]}/{total[name]}")
for text, files in sorted(kinds.items(), key=lambda kv: -len(kv[1]))[:25]:
    print(f"{len(files):4}  {text}")
