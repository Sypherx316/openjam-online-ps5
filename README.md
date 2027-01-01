# OpenJam Online for PS5 (homebrew)

**English** | [Español](README.es.md)

**NBA JAM: On Fire Edition running natively on a jailbroken PS5, with online play.**

A port of [OpenJam Online](https://github.com/Sypherx316/OpenJam-Online). It is not an emulator: the game code
is recompiled for the console. Tried on one console with firmware 11.60.

**No game files and no mods are included.** You need your own copy of the game.

- [Install it](docs/INSTALL.md)
- [Build it](docs/BUILDING.md)

## Highlights

- **4K** (3840x2160), rendered at 3x.
- **5.1 surround** sound.
- **Voice chat** with the DualSense microphone, muted with R3.
- **Online play** on SERVER OPENJAM: accounts, friends, invitations, rooms and chat.
- **Community mods**, chosen inside the game.
- **PlayStation buttons** on screen.

## What you can do

"Confirmed" means it has been seen working on the console. "Included" means it is in the build but has not been
fully tried on a PS5.

### Picture, sound and controllers

| Feature | Status |
|---|---|
| Game starts and runs at normal speed | Confirmed |
| 4K picture. Uses more than 4.5 GB of memory; steps down if a start does not last a minute | Confirmed |
| 5.1 surround, with stereo fallback | Confirmed in the console log; not yet checked by ear |
| DualSense controller | Confirmed |
| Up to four controllers on one console, two while online | Included |
| PlayStation buttons in menus and online panels (needs `tools/prepare_ps5.py`) | Confirmed |
| App icon and background art | Confirmed |
| Quit from the game menu, including while online | Confirmed |

### Online

| Feature | Status |
|---|---|
| Sign in to SERVER OPENJAM | Confirmed |
| Text chat | Confirmed |
| Voice chat with the DualSense microphone or a headset | Microphone confirmed; not yet tried in a match |
| On-screen keyboard to type with the controller | Included |
| Friends list, friend requests and match invitations | Included |
| Rooms of up to 8 players, with a private (invite only) option | Included |
| See which game each player is on (base game or which mod) | Included |
| Full online match, PS5 against another player | Included |
| Online Arena, Road Trip co-op (experimental) and leaderboards | Included |
| Switch user from the friends panel, without editing files | Included |
| One device per account: asks before taking over a session | Included |

### Mods, saves and extras

| Feature | Status |
|---|---|
| Mod chooser on the main menu; the game restarts with the mod | Confirmed |
| Mods found from the `mods` folder, with no `mods.list` | Confirmed |
| Modded players in Choose Teams | Confirmed |
| Team selection in the Legends mod (needs `tools/prepare_ps5.py`) | Confirmed |
| A separate save for the base game and each mod | Included |
| Progress synced with your online account | Included |
| Achievement list from the trophy icon on the main menu | Included |

## Controls

| Where | Button | Does |
|---|---|---|
| Main menu | Triangle | Opens the mod list |
| Main menu | Square | Opens the friends panel |
| Online | R1 + Square | Opens the friends panel, or answers an invitation |
| Online | R3 | Mutes and unmutes your microphone |
| On-screen keyboard | D-pad / Cross | Move / type |
| On-screen keyboard | Square / Triangle | Delete / space |
| On-screen keyboard | Options / Circle | Send / go back |

Everyone in a match must use the same mod, or none.

## What is new (31 December 2026)

- If the server refuses the saved key, the game asks for your password. Confirmed.
- At that question, Circle once plays offline. Not yet tried on the console.
- Changing user warns about progress not uploaded only when something is waiting. Not yet tried on the console.
- A refused key is no longer sent again and again. Not yet tried on the console.

## What is new (30 December 2026)

- 4K rendering.
- 5.1 surround output.
- Voice chat with the DualSense microphone, muted with R3.
- The game or mod each player is using is shown next to their name.
- The temporary audio meter used during testing was removed.

## Earlier PS5 work

- Start-up, file paths and memory handling adapted to the console.
- Game clock fixed (the game ran far too fast).
- New audio output (choppy sound fixed).
- DualSense support, up to four controllers.
- Network sockets set up the way the console allows.
- Each console gets its own online identity.
- Clean exit to the console menu.
- Mod switching restarts the app through the system, and each mod keeps its own save folder.

## Known limits

- A full online match and long play sessions have not been tried. Sound has been heard getting worse after a long
  time in the menu; cause unknown.
- Closing the game from the PS button within a minute of starting can lower the render scale on the next start.
- The server must be given as a numeric IP address.
- There is no automatic installer.
- The app writes a short log to `/data/openjam/boot.log`. Keep that file if something fails.

## What is in this repository

| Folder | Contents |
|---|---|
| `port/` | Start-up code, console compatibility headers, SDL3 audio, microphone and controller drivers, patches and build scripts |
| `tools/` | PC tools: prepare the app folder from your own game, make PlayStation button art, upload to the console |
| `docs/` | Install and build instructions |

The ready-to-use app is [release/NbaJam-online-Ps5.zip](release/NbaJam-online-Ps5.zip). It has no game files and no mods.

## Credits

- [OpenJam](https://github.com/GTTeancum/OpenJam), the native PC port, by GTTeancum. OpenJam Online is its community continuation.
- [ReXGlue](https://github.com/rexglue/rexglue-sdk), the runtime this port is built on.
- [PS5_Vulkan](https://github.com/mpereiraesaa/PS5_Vulkan) by mpereiraesaa, the toolchain and Vulkan driver used to build.
- [ps5-native-app-boilerplate](https://github.com/blackbearreloaded/ps5-native-app-boilerplate) by BlackBearReloaded:
  the clean-room `libc.prx` shipped in the app, and the packaging tools (GPL-3.0-or-later).
- elripalda's PS5 port, which showed the graphics settings the console needs.

## Licensing

The port code and tools in this repository are licensed under [GPL-3.0-or-later](LICENSE).

The executable links GPL code. Its source is this repository, the game and engine sources in
[release/OpenJam-3.0-source.tar.gz](release/OpenJam-3.0-source.tar.gz), and the public projects listed in Credits
([docs/BUILDING.md](docs/BUILDING.md)). OpenJam by GTTeancum has no license file of its own; OpenJam Online is
published with GTTeancum's permission, and this repository's license does not cover GTTeancum's code.

This project is not affiliated with or endorsed by EA, the NBA or Sony.
