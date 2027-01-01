# Build

**Building from a clean clone of this repository has not been tested.** The scripts are the ones used on the
author's machine, with fixed paths, and they depend on things that are not in this repository.

## What you need

- WSL with Ubuntu, `clang-21`, `ninja`, `python3`.
- [PS5_Vulkan](https://github.com/mpereiraesaa/PS5_Vulkan) (GPL-3.0), commit `27f6d61`, in
  `/root/ps5gfx/PS5_Vulkan`, built following its own instructions: the scripts use its payload SDK, the RADV
  static library and `build/host/ps5-native-tool`.
- The OpenJam Online 3.0 sources ([release/OpenJam-3.0-source.tar.gz](../release/OpenJam-3.0-source.tar.gz)), **already built
  for Linux**:
  - engine (ReXGlue 0.13.1 plus the OpenJam changes) in `/root/openjam/rexglue-src`, with its `build` folder;
  - port in `/root/openjam/openjam`, with its `build` folder, including the code recompiled from your own copy
    of the game;
  - the installed SDK headers in `/root/openjam/sdk/include`.

The Linux build matters: `port/compilar.py` repeats the compile commands recorded in its `build.ninja`.

## Steps

From Windows, inside the repository:

```powershell
wsl -d Ubuntu -u root -- bash port/preparar.sh
```

```powershell
wsl -d Ubuntu -u root -- python3 -I port/compilar.py
```

```powershell
wsl -d Ubuntu -u root -- bash port/enlazar.sh
```

1. `preparar.sh` makes a patched copy of the engine in `/root/openjam-ps5`. The originals are only read.
2. `compilar.py` compiles engine, libraries and game. Errors go to `/root/openjam-ps5/errors.txt`.
3. `enlazar.sh` links and signs. The app folder is left in `/root/openjam-ps5/PPSA99101`, with no game files.

The app gets the toolchain's generic icon. Put your own art in `sce_sys` if you want another one.

The linked executable contains code recompiled from the game, so think carefully before distributing it.
