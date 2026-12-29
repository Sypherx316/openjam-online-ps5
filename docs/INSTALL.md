# Install

This is a test build installed by hand.

## What you need

- A jailbroken PS5. Only firmware 11.60 has been tried.
- On the console: **ShadowMountPlus** (registers apps placed in `/data/homebrew`) and
  **PS5 Web File Manager** (port 8888).
- About 5 GB free on the console with three mods, less without mods.
- A Windows PC on the same network with:
  - OpenJam Online 3.0, with your own copy of the Xbox 360 game already extracted. If the game runs on the PC,
    it is the right version.
  - Your mods, installed with its Mod Manager (optional).
  - Python 3 with Pillow: `py -m pip install pillow`
  - This repository.
- The `PPSA99101` app folder (`eboot.bin`, `sce_sys`, `sce_module`). It is not published here; see
  [BUILDING.md](BUILDING.md).

## 1. Prepare the folder

```powershell
py tools\prepare_ps5.py "C:\path\to\PPSA99101" "C:\path\to\your game" "C:\path\to\output"
```

The output folder must be new and outside the game folder. Add `--no-mods` to leave mods out.

The tool copies your game and mods, writes the mod list with the console's paths, and makes PlayStation button
art from your game. Your PC install is not changed. Saves and account files are not copied.

The result contains game files. **Do not share it.**

## 2. Add your account (online play)

Create your account on the server's web page. Then create `openjam_online.ini` inside
`output\PPSA99101`:

```ini
server=SERVER.IP.ADDRESS
port=36000
usuario=YourUsername
clave=YourGameKey
```

The server must be a numeric IP address. Do not share this file.

## 3. Upload

Start PS5 Web File Manager on the console, close the game if it is open, then:

```powershell
py tools\upload.py <console ip> "C:\path\to\output\PPSA99101" /data/homebrew
```

It takes a while: every file is sent over your network, and files already there are overwritten.

## 4. Play

Open **OpenJam Online** from the console menu.

- **Y** (triangle) on the main menu changes mods. The app restarts to load the chosen one.
- Everyone in a match must use the same mod, or none.
- To close the game, use its own exit option, or press PS, select the game, press Options and choose
  Close Game.
- A DNS blocker such as nanoDNS does not affect the connection, because the server is reached by IP address.

## If something fails

Get `/data/openjam/boot.log` from the console and keep it with a note of what you were doing.
