# OpenJam Online for PS5 (homebrew)

A test port of [OpenJam Online](https://github.com/GTTeancum/OpenJam) 3.0 to jailbroken PS5 consoles.
Tried on one console with firmware 11.60.

**No game files and no mods are included.** You need your own copy of the game.

- [Install it](docs/INSTALL.md)
- [Build it](docs/BUILDING.md)

## Status (30 December 2026)

| Feature | Status |
|---|---|
| Game starts and shows picture, at normal speed | Works |
| Sound, including 5.1 surround | Works |
| Voice chat with the DualSense microphone (R3 mutes it) | Microphone works; not yet tried in a match |
| DualSense controller | Works |
| PlayStation buttons in menus and online panels (needs `tools/prepare_ps5.py`; copying by hand shows Xbox buttons) | Works |
| App background art | Works |
| Sign in to SERVER OPENJAM, chat | Works |
| Mod chooser (Y on the main menu), modded players in Choose Teams | Works |
| Mods found from the `mods` folder, with no `mods.list` | Works |
| Picking a team in the Legends mod (needs `tools/prepare_ps5.py`) | Works |
| Quit from the game menu, including while online | Works |
| 4K picture (3840x2160). Uses more than 4.5 GB of memory | Works |

### Not tested yet

- A full online match between a PS5 and another player.
- Friends list and invitations.
- Saved games and progress after closing and reopening, including one save per mod.
- The game's own typefaces in the chat and mod list.
- Long play sessions. Sound has been heard getting worse after a long time in the menu; cause unknown.

### Not available

- On-screen keyboard or sign-in screen.
- Server names: the server must be given as a numeric IP address.
- An automatic installer.

The app writes a short log to `/data/openjam/boot.log`. Keep that file if something fails.

## What is in this repository

| Folder | Contents |
|---|---|
| `port/` | Start-up code, console compatibility headers, SDL3 audio, microphone and controller drivers, patches and build scripts |
| `tools/` | PC tools: prepare the app folder from your own game, make PlayStation button art, upload to the console |
| `docs/` | Install and build instructions |

No executable is published here.

## What was changed for the PS5

- Start-up, file paths and memory handling.
- Game clock (the game ran far too fast).
- New audio output (choppy sound fixed).
- DualSense support.
- Network sockets set up the way the console allows.
- Each console gets its own online identity.
- Clean exit to the console menu.
- Mod switching restarts the app through the system, and each mod keeps its own save folder.

## Credits

- [OpenJam](https://github.com/GTTeancum/OpenJam), the native PC port, by GTTeancum. OpenJam Online is its community continuation.
- [ReXGlue](https://github.com/rexglue/rexglue-sdk), the runtime this port is built on.
- [PS5_Vulkan](https://github.com/mpereiraesaa/PS5_Vulkan) by mpereiraesaa, the toolchain and Vulkan driver used to build.
- elripalda's PS5 port, which showed the graphics settings the console needs.

## Licensing

No license has been chosen yet for this repository as a whole. `port/enlazar.sh` follows a GPL-3.0-or-later link
recipe (see [LICENSES/GPL-3.0.txt](LICENSES/GPL-3.0.txt)), and the executable it links includes GPL code:
whoever distributes that executable must also offer its source code.

This project is not affiliated with or endorsed by EA, the NBA or Sony.
