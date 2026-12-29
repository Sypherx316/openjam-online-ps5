# Install (step by step)

You only copy folders and files. The one optional program gives you PlayStation button pictures (see the end).

## Before you start

You need:

1. A jailbroken PS5 with **ShadowMountPlus**. Only firmware 11.60 has been tried.
2. A way to copy files to the console (FTP, PS5 Web File Manager or similar).
3. **OpenJam Online 3.0 already working on your PC**, with your own copy of the game.
4. The app ZIP (`PPSA99101`). It is not published in this repository.

## Step 1: copy the app

Unzip the app. You get a folder called **`PPSA99101`**. Do not rename it.

Copy that folder to the console, inside `/data/homebrew/`.

## Step 2: copy your game

Open the game folder on your PC. Copy these six things **inside** `/data/homebrew/PPSA99101/`:

| Copy this | It is a |
|---|---|
| `data` | folder |
| `metadata` | folder |
| `ui` | folder |
| `default.xex` | file |
| `options.viv` | file |
| `ArcadeInfo.xml` | file |

## Step 3: copy your mods (only if you want them)

In the same game folder on your PC there is a folder called `mods`.
Copy the whole `mods` folder inside `/data/homebrew/PPSA99101/`.

The app finds them by itself.

## Step 4: copy your online account (only to play online)

In the same game folder on your PC there is a file called `openjam_online.ini`.
Copy it inside `/data/homebrew/PPSA99101/`.

The line `server=` in that file must be a number (like `203.0.113.10`), not a name.
Do not share that file: it has your password.

## Check

The console should look like this:

```
/data/homebrew/PPSA99101/
    eboot.bin              <- from the app ZIP
    sce_module/            <- from the app ZIP
    sce_sys/               <- from the app ZIP
    data/                  <- your game
    metadata/              <- your game
    ui/                    <- your game
    default.xex            <- your game
    options.viv            <- your game
    ArcadeInfo.xml         <- your game
    mods/                  <- your mods (optional)
    openjam_online.ini     <- your account (optional)
```

## Play

Open **OpenJam Online** from the console menu.

- **Triangle** on the main menu changes mods. The app restarts.
- Everyone in a match must use the same mod, or none.
- To close: use the game's exit option.

If something fails, keep the file `/data/openjam/boot.log` and note what you were doing.

## Optional: PlayStation button pictures

The menus show Xbox button pictures. To get PlayStation ones, prepare the folder on a Windows PC before
copying it (Python 3 with Pillow: `py -m pip install pillow`):

```powershell
py tools\prepare_ps5.py "C:\path\to\PPSA99101" "C:\path\to\your game" "C:\path\to\output"
```

It does the base game and every mod. Then copy `output\PPSA99101` to `/data/homebrew`. If you add or update a
mod, prepare the folder again. The result contains game files. **Do not share it.**
