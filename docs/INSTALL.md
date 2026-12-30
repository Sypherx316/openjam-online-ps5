# OpenJam Online for PS5: install guide

**English** | [Español](INSTALL.es.md)

This guide goes from your game file to playing on the PS5, one step at a time. Text in *italics* is what you
should see after a step.

**You must have your own copy or backup of the game.** It is a single file of about 892 MB (Windows shows about
850 MB), with no extension, named:

```
B3B890C25C6BBFA71CF19CEC1A037410A2265FEC58
```

**You cannot just copy that file to your PS5 and play it like a disc.** The Xbox Live Arcade game is one packed
file. First it has to be unpacked into folders and files on a Windows PC.

No game files and no mods are included.

## What you need before you start

| You need | Notes |
|---|---|
| A PS5 that can already run homebrew | With ShadowMountPlus and PS5 Web File Manager running. This guide does not explain jailbreaking. Only firmware 11.60 has been tried. |
| A Windows 10 or 11 PC | On the same home network, with about 15 GB free. |
| Your game file | The one named above. |
| `NbaJam-online-Ps5.zip` | The PS5 app. It is in the `release` folder of this repository. |
| Python 3 with Pillow | Only for the automatic way in step 3 (PlayStation buttons and Legends teams). |

The game uses more than 4.5 GB of the console's memory at 4K. If a 4K start does not last a minute, the next one
steps the resolution down.

## Step 1: unpack the game on the PC

1. Open your web browser and go to https://github.com/Sypherx316/OpenJam-Online.
   *You see the project page.*
2. Press **Releases**, on the right side.
3. Under **Assets**, download `OpenJam-Online-2.0-win64.zip` (not the `source` one, not the `linux` one).
4. Right-click the ZIP, choose **Extract All** and pick `C:\Games`.
   *You get the folder `C:\Games\OpenJam-Online-2.0-win64`.*
5. Rename that folder to `NBA JAM`.
   *Inside `C:\Games\NBA JAM` you see `NBA JAM Mod Manager Online.exe`.*
6. Copy your game file next to `NBA JAM Mod Manager Online.exe`.
7. Double-click `NBA JAM Mod Manager Online.exe`. If Windows says it protected your PC, press **More info**, then
   **Run anyway**.
   *The window opens and finds your game.*
8. Press **Unpack it** and wait about a minute.
   *The folder now has a `data` folder and a `default.xex` file.*

### Mods (optional)

1. Keep your `.pkg` mod files in one place. Some come in two parts (`Part_1` and `Part_2`): keep both together.
2. In the Mod Manager press **Install a mod** and choose the file.
3. Repeat for each mod.
   *The folder now has a `mods` folder.*

### Play online (optional)

1. In the Mod Manager press the **PLAY ONLINE** banner.
   *Your browser opens the account page.*
2. Create your account. A code arrives by email: type it to confirm.
3. Download `openjam_online.ini` and put it in `C:\Games\NBA JAM`.

The file looks like this:

```ini
server=SERVER.IP.ADDRESS
port=36000
usuario=YourUsername
clave=YourGameKey
```

It holds your personal game key. **Never share that file.** Each player needs their own account.

## Step 2: get the PS5 app ready

1. Extract `NbaJam-online-Ps5.zip`, for example to `C:\Games\NbaJam-PS5`.
   *You see the folder `PPSA99101` (with `eboot.bin`, `sce_module` and `sce_sys`), `port-source.zip`, the guides
   and the licenses.*

## Step 3: build the COMPLETE PS5 folder on the PC

**Build the whole `PPSA99101` folder on the PC, with everything inside, before you send anything to the PS5.**
Choose one way.

### Way A: automatic (recommended)

It adds the PlayStation buttons and frees your team in the Legends mod.

1. Install Python 3 from https://www.python.org/downloads/. In the installer tick **Add python.exe to PATH**.
2. Extract `port-source.zip`.
   *You see a `tools` folder with `prepare_ps5.py`.*
3. Open that `tools` folder, click the address bar, type `cmd` and press Enter.
   *A black window opens in that folder.*
4. Type this and press Enter:

   ```
   py -m pip install pillow
   ```

5. Type this, changing the first path to where you extracted the app:

   ```
   py prepare_ps5.py "C:\Games\NbaJam-PS5\PPSA99101" "C:\Games\NBA JAM" "C:\Games\PS5-upload"
   ```

   Add ` --no-mods` at the end to leave the mods out.
   *It copies the files and ends with `Ready: C:\Games\PS5-upload\PPSA99101`.*
6. If you play online, copy `openjam_online.ini` from `C:\Games\NBA JAM` into `C:\Games\PS5-upload\PPSA99101`.
   The tool never copies it by itself.

The output folder must be new, and outside the game folder. Your game folder is not changed.

### Way B: by hand

The menus show Xbox buttons, and team selection stays locked in the Legends mod.

1. Open `C:\Games\NBA JAM` and copy **into `PPSA99101`**:
   - folder `data`
   - folder `metadata`
   - folder `ui`, if your game folder has one
   - file `default.xex`
   - file `options.viv`
   - file `ArcadeInfo.xml`
2. If you have mods, copy the whole `mods` folder too.
3. If you play online, copy `openjam_online.ini` too.

### Check the folder

`PPSA99101` must have at least: `eboot.bin`, `sce_module`, `sce_sys`, `data`, `default.xex` and `options.viv`.

| What is in it | Approximate size |
|---|---|
| Base game only | about 1 GB |
| Base game and all 3 mods | about 3.3 GB (Windows may show 3.1 GB) |

**This folder contains your game and your account: do not share it.**

## Step 4: copy the finished folder to the PS5

Pick one option. Both end the same way: `/data/homebrew/PPSA99101` on the console.

### Option A: with a USB drive

1. If needed, format the USB drive as **exFAT**. *Formatting erases everything on it.*
2. Copy the whole `PPSA99101` folder to the USB drive.
3. Plug the drive into the PS5 and open **PS5 Web File Manager** on the console.
4. Open the USB drive (usually `/mnt/usb0`).
5. Select `PPSA99101` and choose **Copy**.
6. Go to `/data/homebrew` and choose **Paste**.

### Option B: over the network, without USB

1. Leave PS5 Web File Manager running on the console.
2. On the PS5, find the IP address: **Settings > Network > Connection Status > View Connection Status**
   (for example `192.168.1.50`).
3. In the browser on your PC type `http://`, the IP and `:8888`. Example: `http://192.168.1.50:8888`.
4. Go to `/data/homebrew`, press **Upload folder** and choose `PPSA99101`.
5. Leave the page open until it finishes.
   *With all the mods it takes a while.*

## Step 5: play

1. Wait for **OpenJam Online** to appear on the PS5 home screen, and open it.
2. Press **Square** on the main menu for the friends panel.
3. Press **Triangle** on the main menu for the mod list (the game restarts).
4. To close, use the game's exit option.

| Button | Does |
|---|---|
| Triangle (main menu) | Mod list |
| Square (main menu) | Friends panel |
| R1 + Square | Friends panel, or answer an invitation |
| R3 | Microphone on and off |
| On-screen keyboard: Cross, Square, Triangle | Type, delete, space |
| On-screen keyboard: Options, Circle | Send, go back |

### Play online with a friend

1. Both players need their own account and the same mod, or none.
2. Open the friends panel, add your friend by user name and send the invitation.
3. Your friend presses R1 + Square and accepts.
4. Pick teams and play.

### Sound

For 5.1, set the PS5 audio output to your sound system or bar in the console's sound settings.

## Later

- **Add a mod:** close OpenJam Online on the PS5, install the mod on the PC (step 1), then repeat steps 3 and 4
  with a new output folder.
- **Update the app:** close OpenJam Online and copy only the new `eboot.bin` into `/data/homebrew/PPSA99101`.
  Your saves and settings stay.

## If something fails

| Problem | What to do |
|---|---|
| `missing default.xex` or `data` | The game was not unpacked, or it is in another folder. Check step 1. |
| `py` is not recognized | Install Python again with **Add python.exe to PATH** ticked, and open a new window. |
| `already exists: choose a new output folder` | Use another output folder name. |
| The upload does not connect | Check the IP and that PS5 Web File Manager is running. |
| The upload stops at `eboot.bin` | Close OpenJam Online on the PS5 and try again. |
| The menus show Xbox buttons | Build the folder with Way A. |
| Online says wrong user or password | Download `openjam_online.ini` again and copy it into `PPSA99101`. |
| The picture is less sharp than before | A start did not last a minute. Set `resolution_scale = 3` in `nbajam_video.toml`, next to `eboot.bin`. |
| The game fails on the console | Keep the file `/data/openjam/boot.log`. |
