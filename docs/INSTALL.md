# Install OpenJam Online on a PS5 (from zero)

No experience needed. Do the steps in order and do not skip any.

**Read this first: you cannot just copy your game to the PS5 and play.** It is not like putting in a disc. Your
game is **one single packed file**, and the PS5 cannot open it. First you have to **unpack it** into normal
folders and files. You do that on a Windows PC with our free program, the **NBA JAM Mod Manager Online**, from
our GitHub page: **https://github.com/Sypherx316/OpenJam-Online**. Step 1 shows you how.

```
your game file  ->  (PC) unpack it  ->  (PC) get it ready for PS5  ->  send to the PS5  ->  play
```

## Before you start: get these four things

| You need | What it is |
|---|---|
| A PS5 that can run homebrew | Already jailbroken, with **ShadowMountPlus** and **PS5 Web File Manager** running. This guide does not explain how to do that. Only firmware 11.60 has been tried. |
| A Windows 10 or 11 PC | On the same home network as the PS5, with about **15 GB free**. |
| Your game file | Your own copy of *NBA JAM: On Fire Edition* from Xbox Live Arcade. It is **one file** of about 850 MB, with a long name of letters and numbers and **nothing like `.zip` at the end**. |
| The PS5 app ZIP | The ZIP that has a folder called `PPSA99101` inside. It is not published here. |

## Step 1: unpack your game (on the PC)

1. Go to **https://github.com/Sypherx316/OpenJam-Online**. On the right side press **Releases**, then, under
   **Assets**, download **`OpenJam-Online-2.0-win64.zip`**. (Not the one that says `source` or `linux`.)
2. Make a new folder: `C:\Games\NBA JAM`.
3. Right-click the ZIP you downloaded, choose **Extract All**, and choose that folder.
4. Copy your game file into the same folder, where you see **`NBA JAM Mod Manager Online.exe`**.
5. Double-click **`NBA JAM Mod Manager Online.exe`**.
   If Windows says it protected your PC, press **More info**, then **Run anyway**.
6. It finds your game and asks to unpack it. Press **Unpack it** ("Desempaquetar" if your Windows is in
   Spanish). Wait until it finishes, about a minute.

**You did it right if** the folder now has a folder called `data` and a file called `default.xex`.

### Mods (optional)

Mods are files ending in `.pkg`. Some come in two parts (`Part_1` and `Part_2`): keep both together. In the Mod
Manager press **Install a mod**, pick the file and wait a few minutes.

### Online account (optional, only to play against other people)

1. In the Mod Manager, press the **PLAY ONLINE** banner and follow it: it opens a web page where you create your
   account (a code arrives in your email) and download a file called **`openjam_online.ini`**.
2. That file must end up in `C:\Games\NBA JAM`.

Do not send that file to anyone: it is the key to your account.

## Step 2: get it ready for the PS5 (on the PC)

1. Install [Python](https://www.python.org/downloads/windows/). **On the first screen of its installer, tick
   "Add python.exe to PATH"**, then press Install.
2. Make a folder `C:\PS5`. Extract the app ZIP into it. You now have `C:\PS5\PPSA99101`.
3. Inside `C:\PS5` there is also `port-source.zip`. Extract it into a new folder `C:\PS5\source`.
4. Press the Windows key, type **PowerShell** and open it.
5. Copy this line, paste it in PowerShell (right-click pastes) and press Enter. Wait until it stops:

```powershell
py -m pip install pillow
```

6. Then do the same with this line. If your game is in another folder, change that part:

```powershell
py C:\PS5\source\tools\prepare_ps5.py "C:\PS5\PPSA99101" "C:\Games\NBA JAM" "C:\PS5\ready"
```

It takes a few minutes. It copies your game and mods, and puts **PlayStation buttons** in the menus. Your game
folder is not changed.

**You did it right if** near the end it says `Ready`.

7. **Online only:** copy `openjam_online.ini` from `C:\Games\NBA JAM` into `C:\PS5\ready\PPSA99101`.

## Step 3: send it to the PS5

1. On the PS5, start **PS5 Web File Manager** the way you normally start your homebrew tools.
2. Find the console's IP address: **Settings > Network > Connection Status > View Connection Status**. It looks
   like `192.168.1.50`.
3. In PowerShell, paste this line, **change the numbers to your console's** and press Enter:

```powershell
py C:\PS5\source\tools\upload.py 192.168.1.50 "C:\PS5\ready\PPSA99101" /data/homebrew
```

It sends several gigabytes, so leave the PC and the console on until it says `done`.

## Step 4: play

Open **OpenJam Online** on the PS5 home screen.

- **Triangle** on the main menu opens the mod list. The game restarts into the mod you pick.
- To play online with someone, both of you must use the same mod, or none.
- To close, use the game's own exit option.

## If something goes wrong

| What you see | What to do |
|---|---|
| PowerShell says `py` is not recognized | Install Python again and tick "Add python.exe to PATH". Then open PowerShell again. |
| `already exists: choose a new output folder` | Delete `C:\PS5\ready` and run the line again. |
| `missing default.xex, data` | The game was not unpacked, or the folder in the line is not your game folder. Do step 1. |
| The upload cannot connect | Check the numbers of the IP and that PS5 Web File Manager is running. |
| The upload stops at `eboot.bin` | Close OpenJam Online on the PS5 and upload again. |
| The game fails on the console | Keep the file `/data/openjam/boot.log` and note what you were doing. |

If you add a mod later, do steps 2 and 3 again.

**The folder you made contains your game. Do not share it.**
