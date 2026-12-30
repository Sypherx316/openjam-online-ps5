# OpenJam Online for PS5: install guide

**You must have your own copy or backup of the game.** It is a single file of about 892 MB (Windows shows about
850 MB), with no extension, named:

```
B3B890C25C6BBFA71CF19CEC1A037410A2265FEC58
```

**You cannot just copy the game to your PS5 and play it like a disc.** The Xbox Live Arcade game is one packed
file. First you have to unpack it into folders and files on a Windows PC.

OpenJam Online for PS5 is a homebrew test version. No game files or mods are included.

GitHub: https://github.com/Sypherx316/OpenJam-Online

## What you need before you start

- A **PS5 that can already run homebrew** (jailbroken), with ShadowMountPlus and PS5 Web File Manager running.
  This guide does not explain jailbreaking. Only firmware 11.60 has been tried.
- A **Windows 10 or 11 PC** on your home network, with about 15 GB free.
- **Memory for 4K:** the game uses more than 4.5 GB of the console's memory. If a 4K start does not last a minute,
  the next one steps the resolution down.
- **Your game file.**
- **The PS5 app ZIP**, which has a folder called `PPSA99101` (it is not published on GitHub).

## Step 1: unpack the game on the PC

1. Open your web browser and go to https://github.com/Sypherx316/OpenJam-Online.
   *You see the project page.*
2. Press **Releases**, on the right side.
3. Under **Assets**, download `OpenJam-Online-2.0-win64.zip` (not the `source` one, not the `linux` one).
4. Create the folder `C:\Games\NBA JAM`.
5. Right-click the ZIP, choose **Extract All** and pick that folder.
   *Inside you see `NBA JAM Mod Manager Online.exe`.*
6. Copy your game file next to `NBA JAM Mod Manager Online.exe`.
7. Double-click `NBA JAM Mod Manager Online.exe`. If Windows says it protected your PC, press **More info**, then
   **Run anyway**.
   *The window opens and finds your game.*
8. Press **Unpack it** (**Desempaquetar** on a Spanish Windows) and wait about a minute.
   *The folder now has a `data` folder and a `default.xex` file.*

### Mods (optional)

If you have `.pkg` mods (some come in two parts, `Part_1` and `Part_2`: keep them together), press
**Install a mod** in the Mod Manager.

In this version, team selection may be locked in the Legends mod.

### Play online (optional)

In the Mod Manager press the **PLAY ONLINE** banner, create your account on the web page (a code arrives by
email) and download `openjam_online.ini`. Put it in `C:\Games\NBA JAM`. **Never share that file.**

## Step 2: build the COMPLETE PS5 folder on Windows, first

**Before you send anything to the PS5, build the whole `PPSA99101` folder on Windows, with everything inside.**
Copy it to the console only when it is finished.

1. Extract the PS5 app ZIP.
   *You see a `PPSA99101` folder with `eboot.bin`, `sce_module` and `sce_sys`.*
2. Open `C:\Games\NBA JAM` and copy **into `PPSA99101`**:
   - folder `data`
   - folder `metadata`
   - folder `ui`
   - file `default.xex`
   - file `options.viv`
   - file `ArcadeInfo.xml`
3. If you have mods, copy the whole `mods` folder too.
4. If you will play online, copy `openjam_online.ini` too.

**Approximate size of the finished folder:**

| What is in it | Size |
|---|---|
| Base game only | about 1 GB |
| Base game and all 3 mods | about 3.3 GB (Windows may show 3.1 GB) |

**This folder contains your game: do not share it.**

## Step 3: copy the finished folder to the PS5 (pick one option)

Both end the same way: `/data/homebrew/PPSA99101` on the console.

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

## Step 4: play

1. Open **OpenJam Online** on the PS5 home screen.
2. On the main menu, **Triangle** opens the mod list (the game restarts).
3. Everyone in a match must use the same mod, or none.
4. To close, use the game's exit option.

**If you add a mod later:** close OpenJam Online on the PS5 and repeat steps 2 and 3.

## If something fails

| Problem | What to do |
|---|---|
| `default.xex` or `data` is missing | The game was not unpacked, or it is in another folder. Check step 1. |
| The upload does not connect | Check the IP and that PS5 Web File Manager is running. |
| The upload stops at `eboot.bin` | Close OpenJam Online on the PS5 and try again. |
| The game fails on the console | Keep the file `/data/openjam/boot.log`. |
