"""Put together the folder to upload to the PS5, from the app and your own game.

usage: py prepare_ps5.py <app folder> <game folder> <output folder> [--no-mods]

<app folder>    PPSA99101 as downloaded (eboot.bin, sce_sys, sce_module)
<game folder>   your PC install of OpenJam Online 3.0, with your own game and any mods
<output folder> a new folder; upload it to /data/homebrew on the console

Nothing in the app or game folders is changed. The result holds game files: do not share it.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "PPSA99101"
REQUIRED = ("default.xex", "data", "options.viv")
OPTIONAL = ("ArcadeInfo.xml", "metadata", "ui")
BOUNCE = Path("data/xenon/fe/bounce")
# Accounts, saves and PC-only files stay on the PC.
PRIVATE = ("openjam_online*.ini*", "openjam_voz.ini", "gamertag.txt", "saves", "logs", "*.log",
           "*.exe", "*.dll", "*.antes*", "*.before*", "ui.original")
APP_ROOT = "/app0"  # where the console mounts the app folder


def unlock_legends(root):
    """Legends locks both Road Trip teams; free the user's side (Team index 0)."""
    for path in root.glob("mods/*legends*/data/common/gamemode/rc_*.xml"):
        lines = path.read_bytes().splitlines(True)
        for i, line in enumerate(lines):
            if b'<Team index="0"' in line:
                for key in (b"teameditable", b"playereditable"):
                    line = line.replace(key + b'="false"', key + b'="true"')
                lines[i] = line
        path.write_bytes(b"".join(lines))


def console_mod_list(game, target):
    """mods.list holds the PC's folders: write the console's ones into every game root."""
    source = game / "mods.list"
    if not source.is_file():
        print("no mods.list: open the Mod Manager once, or the mod chooser stays empty")
        return
    mods = [m for m in (target / "mods").iterdir() if m.is_dir()]
    present = {m.name for m in mods}
    lines = ["active base"]
    for line in source.read_text(encoding="utf-8-sig").splitlines():
        if not line.startswith("mod "):
            continue
        fields = line.split("\t")
        folder = fields[1].replace("\\", "/").rstrip("/").split("/")[-1]
        if fields[0] == "mod base":
            fields[1] = APP_ROOT
        elif folder in present:
            fields[1] = f"{APP_ROOT}/mods/{folder}"
        else:
            continue
        lines.append("\t".join(fields))
    for root in [target, *mods]:
        (root / "mods.list").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))


def playstation_menus(source, dest):
    """Controls screen, tabs and help bar for one game root. True when it was done."""
    if not (source / BOUNCE / "screens/extras/controls.ast").is_file():
        return False
    done = subprocess.run([sys.executable, str(HERE / "make_ps_controls.py"),
                           str(source / BOUNCE), str(dest / BOUNCE)])
    return done.returncode == 0


def main():
    args = [a for a in sys.argv[1:] if a != "--no-mods"]
    if len(args) != 3:
        sys.exit(__doc__)
    app, game, out = (Path(a).resolve() for a in args)
    target = out / NAME
    if not (app / "eboot.bin").is_file():
        sys.exit(f"{app}: eboot.bin is not there")
    missing = [n for n in REQUIRED if not (game / n).exists()]
    if missing:
        sys.exit(f"{game}: missing {', '.join(missing)}")
    if target.exists():
        sys.exit(f"{target} already exists: choose a new output folder")
    if out == game or game in out.parents:
        sys.exit("the output folder cannot be inside the game folder")

    shutil.copytree(app, target, ignore=shutil.ignore_patterns(*PRIVATE))
    names = list(REQUIRED) + [n for n in OPTIONAL if (game / n).exists()]
    if "--no-mods" not in sys.argv and (game / "mods").is_dir():
        names.append("mods")
    for name in names:
        print("copying", name, flush=True)
        source = game / name
        if source.is_dir():
            shutil.copytree(source, target / name, ignore=shutil.ignore_patterns(*PRIVATE))
        else:
            shutil.copy2(source, target / name)
    unlock_legends(target)
    if (target / "mods").is_dir():
        console_mod_list(game, target)

    print("making PlayStation button art", flush=True)
    subprocess.run([sys.executable, str(HERE / "make_ps_buttons.py"),
                    str(game), str(target / "dlc_textures")], check=True)
    (target / "ps-buttons-check.png").unlink(missing_ok=True)
    roots = [(game, target)]
    if (target / "mods").is_dir():
        roots += [(game / "mods" / m.name, m) for m in (target / "mods").iterdir() if m.is_dir()]
    skipped = [s.name for s, d in roots if not playstation_menus(s, d)]
    if skipped:
        print("menus left with Xbox buttons in:", ", ".join(skipped))
    print(f"\nReady: {target}\nAdd your openjam_online.ini, then upload:\n"
          f"  py upload.py <console ip> \"{target}\" /data/homebrew")


if __name__ == "__main__":
    main()
