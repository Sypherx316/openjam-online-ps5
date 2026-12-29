"""Make PlayStation button art for the menus from the user's own copy of the game.

The 360 front-end already carries the PlayStation glyphs (and a controller) next to the Xbox ones.
Each Xbox texture gets a replacement named after the hash of its pixels, which the port loads from
<root>/dlc_textures (dds_textures.cpp). No game art is kept in this file.

usage: py make_ps_buttons.py <game folder> <output folder> [controller.png]
"""
import glob
import io
import os
import struct
import sys

from PIL import Image, ImageChops, ImageDraw, ImageStat

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ast_textures as a  # noqa: E402
import dxt5  # noqa: E402

BOUNCE = "data/xenon/fe/bounce/"
CONTROLS = "screens/extras/controls.ast"
HOWTO = "components/extras/howtoplay.ast"
HELPBAR = "parts/helpbarcallout.ast"

# Variants too different for the match by shape (LB, the small Y, the right stick):
# (archive, entry) of the Xbox picture -> (archive, entry) of the PlayStation one.
EXTRA = {
    (HELPBAR, 12): (CONTROLS, 5),
    (HELPBAR, 16): (CONTROLS, 12),
    (HOWTO, 65): ("components/jamnet/roadtripfeed.ast", 12),
    ("components/jamnet/roadtripfeed.ast", 10): ("components/jamnet/roadtripfeed.ast", 12),
    ("screens/jamprofile/jamprofile.ast", 76): ("components/jamnet/roadtripfeed.ast", 12),
    ("components/online/userteam.ast", 24): (CONTROLS, 12),
    ("screens/online/generic/leaderboards.ast", 43): (CONTROLS, 12),
    # The X of "FILTER" on that screen: the square the same screen carries.
    ("screens/online/generic/leaderboards.ast", 39): ("screens/online/generic/leaderboards.ast", 37),
}

# The bottom help bar keeps the game's own file: each Xbox picture (entries 2..34) has its
# PlayStation one 34 entries further on. Entry 0 is the "NEW!" badge.
EXTRA.update({(HELPBAR, i): (HELPBAR, i + 34) for i in range(2, 35, 2)})

# The pictures the mod list draws itself (<game>/ui/glyph_*.tex), by the pair they stand for.
UI_GLYPHS = {"a": "A", "b": "B", "x": "X", "y": "Y", "lt": "LT", "dpad": "DPAD"}

# (Xbox glyph, PlayStation glyph) as entry numbers in controls.ast.
PAIRS = {
    "LB": (24, 5), "LT": (28, 14), "RB": (38, 20), "RT": (29, 8),
    "A": (25, 6), "B": (31, 11), "X": (32, 10), "Y": (30, 12),
    "LS": (34, 13), "RS-leftright": (26, 17), "RS-updown": (27, 7), "RS-left": (62, 52),
    "DPAD": (33, 9),
}


def port_hash(blob):
    """The file name the port looks for: HashPixels in dds_textures.cpp.

    Its starting value is one digit short of the usual FNV-1a one, so ast_textures.pixel_hash
    does not give the same names.
    """
    start = int.from_bytes(blob[4:8], "big") + 12
    size = int.from_bytes(blob[8:12], "big")
    value = 1469598103934665603
    for byte in blob[start:start + size]:
        value = ((value ^ byte) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return "%016x" % value


def load(game):
    """Every distinct menu texture: {pixel hash: (archive, entry, image, dds bytes)}."""
    found, by_place = {}, {}
    base = os.path.join(game, BOUNCE)
    for path in glob.glob(base + "**/*.ast", recursive=True):
        name = path[len(base):].replace("\\", "/")
        archive = a.Ast(path)
        entries = archive.entries() if callable(archive.entries) else archive.entries
        for index, entry in enumerate(entries):
            try:
                blob = archive.read(entry)
                if blob[:4] != b"XPR2":
                    continue
                dds, _, _ = a.xpr2_to_dds(blob)
                image = Image.open(io.BytesIO(dds)).convert("RGBA")
                key = port_hash(blob)
            except Exception:  # not a DXT texture
                continue
            found.setdefault(key, (name, index, image, dds))
            by_place[(name, index)] = key
    return found, by_place


def shape(image):
    """The visible part on a flat background, at one size, so variants compare."""
    box = image.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    flat = Image.new("RGB", image.size, (90, 40, 90))
    flat.paste(image, (0, 0), image)
    crop = flat.crop(box) if box else flat
    ratio = crop.width / crop.height
    return crop.resize((32, 32), Image.LANCZOS), ratio


def distance(one, two):
    (x, rx), (y, ry) = one, two
    if abs(rx - ry) > 0.2 * max(rx, ry):
        return 999.0
    return sum(ImageStat.Stat(ImageChops.difference(x, y)).mean) / 3


def button(glyph, original):
    """The PlayStation glyph, filling the room the Xbox one filled, as a 128x128 picture.

    128 wide because narrower replacements come out as noise on the console (PS5 photo, 28-dic):
    their rows are shorter than the 32 blocks a linear texture is read in.
    """
    def visible(image):
        return image.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()

    x0, y0, x1, y1 = visible(original)
    sx, sy = 128 / original.width, 128 / original.height
    wide, tall = (x1 - x0) * sx, (y1 - y0) * sy
    art = glyph.crop(visible(glyph))
    scale = min(wide / art.width, tall / art.height)
    # The canvas is stretched back to the original's shape on screen: undo that for the glyph.
    size = (round(art.width * scale), round(art.height * scale * sy / sx * original.width / original.height))
    canvas = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    art = art.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
    canvas.alpha_composite(art, (round(x0 * sx + (wide - size[0]) / 2), round(y0 * sy + (tall - size[1]) / 2)))
    return canvas


def main():
    game, out = sys.argv[1], sys.argv[2]
    controller = sys.argv[3] if len(sys.argv) > 3 else None
    found, by_place = load(game)
    xbox = {n: shape(found[by_place[(CONTROLS, p[0])]][2]) for n, p in PAIRS.items()}
    ps = {n: found[by_place[(CONTROLS, p[1])]] for n, p in PAIRS.items()}
    os.makedirs(out, exist_ok=True)
    chosen = []
    for key, (name, index, image, _) in found.items():
        if image.width > 128 or image.height > 128 or image.width < 32:
            continue
        mine = shape(image)
        score, best = min((distance(mine, ref), n) for n, ref in xbox.items())
        if score < 14:
            chosen.append((best, score, key, name, index, image))
    for best, _, key, _, _, image in chosen:
        with open(os.path.join(out, key + ".dds"), "wb") as handle:
            handle.write(dxt5.encode(button(ps[best][2], image)))
    for xbox_place, ps_place in EXTRA.items():
        key = by_place[xbox_place]
        with open(os.path.join(out, key + ".dds"), "wb") as handle:
            handle.write(dxt5.encode(button(found[by_place[ps_place]][2], found[key][2])))
    ui = os.path.join(os.path.dirname(os.path.abspath(out)), "ui")
    os.makedirs(ui, exist_ok=True)
    for name, pair in UI_GLYPHS.items():
        original = found[by_place[(CONTROLS, PAIRS[pair][0])]][2]
        art = ps[pair][2]
        x0, y0, x1, y1 = original.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
        art = art.crop(art.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
        art.thumbnail((x1 - x0, y1 - y0), Image.LANCZOS)
        picture = Image.new("RGBA", original.size, (0, 0, 0, 0))
        picture.alpha_composite(art, (x0 + (x1 - x0 - art.width) // 2, y0 + (y1 - y0 - art.height) // 2))
        with open(os.path.join(ui, "glyph_" + name + ".tex"), "wb") as handle:
            handle.write(b"NBTX" + struct.pack("<II", *picture.size) + picture.tobytes())
    # The controller picture: a PNG when given, else the one the game has for PlayStation.
    # The Controls screen and How to Play each carry their own copy, with different pixels.
    if controller:
        data = dxt5.encode(Image.open(controller).convert("RGBA").resize((512, 256), Image.LANCZOS))
    else:
        data = found[by_place[(HOWTO, 12)]][3]
    # (CONTROLS, 0) is the PlayStation layout's pad, shown once make_ps_controls.py has run.
    for place in ((HOWTO, 14), (CONTROLS, 22), (CONTROLS, 0)):
        with open(os.path.join(out, by_place[place] + ".dds"), "wb") as handle:
            handle.write(data)
    # A sheet to check by eye: what was found, and what takes its place.
    chosen.sort(key=lambda c: (c[0], c[1]))
    cols, cell = 8, 150
    sheet = Image.new("RGB", (cols * cell, (len(chosen) + cols - 1) // cols * 80), (90, 40, 90))
    draw = ImageDraw.Draw(sheet)
    for i, (best, score, _, name, index, image) in enumerate(chosen):
        x, y = i % cols * cell, i // cols * 80
        for shift, picture in ((4, image), (76, ps[best][2])):
            small = picture.copy()
            small.thumbnail((56, 56))
            sheet.paste(small, (x + shift, y + 4), small)
        draw.text((x + 4, y + 64), f"{best} {score:.0f} {image.width}px", fill="white")
    sheet.save(os.path.join(os.path.dirname(os.path.abspath(out)), "ps-buttons-check.png"))
    print(f"{len(chosen)} button textures + the controller written to {out}")


if __name__ == "__main__":
    main()
