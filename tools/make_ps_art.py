"""Put the PlayStation button pictures inside the menu archives themselves.

The replacements in dlc_textures came out empty on the console (photo, 28 Dec), so each Xbox picture
is pointed at a copy of the game's own PlayStation one: its compressed data is appended to the
archive and the table record is rewritten. The result is game art and is not to be shared.

usage: py make_ps_art.py <game folder> <output folder> [<already changed fe/bounce folder>]

Writes only the archives that change, under <output>/data/xenon/fe/bounce. A file present in the
third folder is used as the starting point instead of the game's.
"""
import glob
import io
import os
import struct
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ast_repack  # noqa: E402
import dxt5  # noqa: E402

from make_ps_buttons import BOUNCE, CONTROLS, EXTRA, HELPBAR, PAIRS, a, distance, load, port_hash, shape


def mapping(game):
    """{hash of an Xbox picture: (archive, entry) of the PlayStation one}."""
    found, by_place = load(game)
    xbox = {n: shape(found[by_place[(CONTROLS, p[0])]][2]) for n, p in PAIRS.items()}
    result = {}
    for key, (_name, _index, image, _) in found.items():
        if image.width > 128 or image.height > 128 or image.width < 32:
            continue
        score, best = min((distance(shape(image), ref), n) for n, ref in xbox.items())
        if score < 14:
            result[key] = (CONTROLS, PAIRS[best][1])
    for xbox_place, ps_place in EXTRA.items():
        result[by_place[xbox_place]] = ps_place
    # A PlayStation picture is never a target, however much it looks like an Xbox one.
    for place in list(result.values()) + [(HELPBAR, i) for i in range(36, 69, 2)]:
        result.pop(by_place.get(place), None)
    return result


def record(archive, index):
    """Where entry number index keeps its flags and its offset, and the flags width."""
    flags = 1 if archive.info2 == 0 else 2
    size = (flags + archive.info3 + archive.offset_bytes + archive.zsize_bytes +
            archive.size_bytes + archive.namesz)
    start = archive.info_off + archive.num * 4 + index * size
    return start, flags, start + flags + archive.info3


def change(source, wanted, originals):
    """The archive's new bytes and how many pictures changed, or None when it holds none."""
    archive = a.Ast(source)
    with open(source, "rb") as handle:
        data = bytearray(handle.read())
    changed = 0
    appended = {}
    for index, entry in enumerate(archive.entries):
        try:
            blob = archive.read(entry)
            if blob[:4] != b"XPR2":
                continue
            place = wanted.get(port_hash(blob))
        except Exception:  # not a texture this tool reads
            continue
        if place is None:
            continue
        other = originals[place[0]]
        theirs = other.entries[place[1]]
        start, flags_width, at = record(other, place[1])
        other.f.seek(start)
        flags = other.f.read(flags_width)
        other.f.seek(at + other.offset_bytes + other.zsize_bytes)
        stored_size = int.from_bytes(other.f.read(other.size_bytes), "little")
        if place not in appended:
            other.f.seek(theirs["offset"])
            raw = other.f.read(theirs["zsize"])
            data.extend(bytes(-len(data) % max(16, 1 << archive.offset_shift)))
            appended[place] = len(data)
            data.extend(raw)
        start, mine_width, at = record(archive, index)
        if mine_width != len(flags):
            sys.exit(f"{source}: the two archives keep their records differently")
        data[start:start + mine_width] = flags
        for value, width in ((appended[place] >> archive.offset_shift, archive.offset_bytes),
                             (theirs["zsize"], archive.zsize_bytes),
                             (stored_size, archive.size_bytes)):
            data[at:at + width] = value.to_bytes(width, "little")
            at += width
        changed += 1
    return (bytes(data), changed) if changed else None


def right_stick(source, target):
    """JAMnet's own "RS" (jamfeed.ast, entry 44) has no PlayStation picture of its size: make one
    from the 64x64 "R" beside it (entry 42)."""
    archive = ast_repack.Archive(source)
    old = Image.open(io.BytesIO(a.xpr2_to_dds(archive.read(archive.entries[44]))[0])).convert("RGBA")
    new = Image.open(io.BytesIO(a.xpr2_to_dds(archive.read(archive.entries[42]))[0])).convert("RGBA")
    if old.size != (32, 32) or new.size != (64, 64):
        sys.exit(f"{source}: not the jamfeed.ast this knows")

    def visible(image):
        return image.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()

    x0, y0, x1, y1 = visible(old)
    art = new.crop(visible(new))
    art.thumbnail((x1 - x0, y1 - y0), Image.LANCZOS)
    picture = Image.new("RGBA", old.size, (0, 0, 0, 0))
    picture.alpha_composite(art, (x0 + (x1 - x0 - art.width) // 2, y0 + (y1 - y0 - art.height) // 2))
    header = bytearray(128)
    header[0:4] = b"DDS "
    struct.pack_into("<II", header, 0x0C, 32, 32)
    header[0x54:0x58] = b"DXT5"
    blob = ast_repack.dds_to_xpr2(bytes(header) + dxt5.encode(picture), "strName")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    archive.write(target, {44: blob})
    check = a.Ast(target)
    for entry in check.entries:
        check.read(entry)
    print("components/jamnet/jamfeed.ast: right stick")


def main():
    game, out = sys.argv[1], sys.argv[2]
    ready = sys.argv[3] if len(sys.argv) > 3 else None
    base = os.path.join(game, BOUNCE)
    wanted = mapping(game)
    originals = {name: a.Ast(os.path.join(base, name)) for name in {p[0] for p in wanted.values()}}
    for path in sorted(glob.glob(base + "**/*.ast", recursive=True)):
        name = path[len(base):].replace("\\", "/")
        source = path
        if ready and os.path.isfile(os.path.join(ready, name)):
            source = os.path.join(ready, name)
        result = change(source, wanted, originals)
        if result is None and source == path:
            continue
        if result is None:
            with open(source, "rb") as handle:
                result = handle.read(), 0
        target = os.path.join(out, BOUNCE, name)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as handle:
            handle.write(result[0])
        # Read back: no changed record may still hold an Xbox picture.
        check = a.Ast(target)
        for entry in check.entries:
            blob = check.read(entry)
            if blob[:4] == b"XPR2" and port_hash(blob) in wanted:
                sys.exit(f"{name}: an Xbox picture is still there")
        print(f"{name}: {result[1]} picture(s)")
    feed = "components/jamnet/jamfeed.ast"
    if os.path.isfile(os.path.join(base, feed)):
        right_stick(os.path.join(base, feed), os.path.join(out, BOUNCE, feed))


if __name__ == "__main__":
    main()
