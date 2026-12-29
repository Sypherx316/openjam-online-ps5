# Install

Test build: you install it by copying folders to the console.

## What you need

- A jailbroken PS5 with **ShadowMountPlus**, and a way to copy files to it (USB, FTP or
  PS5 Web File Manager). Only firmware 11.60 has been tried.
- The app folder `PPSA99101`. It is not published here; see [BUILDING.md](BUILDING.md).
- OpenJam Online 3.0 set up on your PC with your own copy of the Xbox 360 game. If the game runs on the PC,
  it is the right version.

## 1. Copy the app

Copy the `PPSA99101` folder to:

```
/data/homebrew/PPSA99101
```

## 2. Copy your game

From your game folder on the PC, copy these **into** `/data/homebrew/PPSA99101`:

- `data` (folder)
- `metadata` (folder)
- `ui` (folder, for the game's typefaces)
- `default.xex`
- `options.viv`
- `ArcadeInfo.xml`

That is all you need to play the base game.

## 3. Mods (optional)

Your mods are in the `mods` folder inside your game folder on the PC.

1. Copy that `mods` folder to `/data/homebrew/PPSA99101/mods`.
2. Create a text file called `mods.list` in `/data/homebrew/PPSA99101`, and put a copy of it inside each mod
   folder. Write one `mod` line per mod. The spaces between the parts of a `mod` line must be **Tab** characters:

```
active base
mod base	/app0	Base game
mod FOLDER-NAME	/app0/mods/FOLDER-NAME	Name shown in the list
```

`/app0` is what the console calls the app folder. Do not copy the PC's `mods.list`: it has Windows paths.

## 4. Online play (optional)

Create your account on the server's web page. Then create `openjam_online.ini` in
`/data/homebrew/PPSA99101`:

```ini
server=SERVER.IP.ADDRESS
port=36000
usuario=YourUsername
clave=YourGameKey
```

The server must be a numeric IP address. Do not share this file.

## 5. Play

Open **OpenJam Online** from the console menu.

- **Y** (triangle) on the main menu changes mods. The app restarts to load the chosen one.
- Everyone in a match must use the same mod, or none.
- To close the game, use its own exit option, or press PS, select the game, press Options and choose
  Close Game.

If something fails, keep `/data/openjam/boot.log` with a note of what you were doing.

## Optional: PlayStation button pictures

Copied this way, the menus show Xbox button pictures. To get PlayStation ones, and the `mods.list` written
for you, prepare the folder on a Windows PC before copying it (Python 3 with Pillow: `py -m pip install pillow`):

```powershell
py tools\prepare_ps5.py "C:\path\to\PPSA99101" "C:\path\to\your game" "C:\path\to\output"
```

Then copy `output\PPSA99101` to `/data/homebrew`, or send it with
`py tools\upload.py <console ip> "C:\path\to\output\PPSA99101" /data/homebrew` (PS5 Web File Manager).
The result contains game files. **Do not share it.**
