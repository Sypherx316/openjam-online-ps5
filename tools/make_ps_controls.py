"""Make the menus show the PlayStation buttons the game already carries.

Three screens hold an Xbox and a PlayStation version of the same thing; the game picks the Xbox one,
so the PlayStation art is put where the Xbox art was. Nothing changes length.
  controls.ast        mcControlsXenon <-> mcControlsPS3 (and mcCombos*), plus the PS layout's lines
                      moved onto the DualSense picture (Pause goes to Options, not the touchpad)
  carousel.ast        the tab triggers at the top: LB/LT frames place the L1/L2 art
  helpbarcallout.ast  the bottom help bar (Back, Select...): the Xbox icon sprite places the PS art
Run it on the user's own copy of the game: the result is game art and is not to be shared.

usage: py make_ps_controls.py <original fe/bounce folder> <output folder>
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apt  # noqa: E402
import apt_movie  # noqa: E402

CONTROLS = "screens/extras/controls.ast"
CAROUSEL = "components/carousel.ast"
HELPBAR = "parts/helpbarcallout.ast"

PAIRS = (("mcControlsXenon", "mcControlsPS3"), ("mcCombosXenon", "mcCombosPS3"))
FIELDS = ((8, 4), (12, 24))  # character, then the six numbers of its matrix

# Lines of the PlayStation layout: (x scale, y scale, x, y) as shipped -> as wanted.
# A horizontal piece is 4 units long per x scale, a vertical one 4 per y scale, centred on x, y.
LINES = {
    (36.5, 1.0, 104.0, -166.0): (24.75, 1.0, 127.0, -166.0),   # Pause, across
    (1.0, 28.0, 31.0, -110.5): (1.0, 20.5, 78.0, -127.0),      # Pause, down to Options
    (7.25, 1.0, 162.0, -40.0): (9.0, 1.0, 159.0, -40.0),       # circle
    (14.25, 1.0, 148.0, -11.0): (15.4, 1.0, 145.8, -11.0),     # cross
    (1.0, 11.0, 83.0, -3.0): (1.0, 12.75, 83.0, -6.5),         # square, up to the button
    (1.0, 12.5, 56.0, 58.0): (1.0, 15.25, 56.0, 53.5),         # right stick, up to the stick
}


class Movie:
    def __init__(self, path):
        self.screen = apt.Screen(path)
        self.movie = apt_movie.Payload(bytes(self.screen.apt))
        self.movie.character(struct.unpack_from(">I", self.screen.const, 0x14)[0])

    def frames(self, character):
        """The PlaceObject bodies of each frame of a sprite."""
        m = self.movie
        sprite = m.done[m.u32(m.table[1] + character * 4)]["offset"] + 16
        count, at = m.u32(sprite), m.u32(sprite + 4)
        for f in range(count):
            items, table = m.u32(at + f * 8), m.u32(at + f * 8 + 4)
            found = [m.u32(table + i * 4) for i in range(items)]
            yield [item + 4 for item in found if m.u32(item) == 3]

    def placed(self, character):
        """The character each frame places first, and where that is written."""
        return [(self.movie.u32(bodies[0] + 8), bodies[0] + 8) for bodies in self.frames(character)]


def controls(source, dest):
    movie = Movie(source)
    data = movie.screen.apt
    done = set()
    for bodies in movie.frames(movie.movie.u32(apt_movie.placement(movie.movie, "mcControlsPS3") + 8)):
        for body in bodies:
            a, _b, _c, d, x, y = struct.unpack_from(">6f", data, body + 12)
            key = tuple(round(v, 2) for v in (a, d, x, y))
            if key in LINES:
                a, d, x, y = LINES[key]
                struct.pack_into(">6f", data, body + 12, a, 0.0, 0.0, d, x, y)
                done.add(key)
    # The two straight pieces drawn mirrored keep their sign: none of LINES is one.
    if done != set(LINES):
        sys.exit("controls.ast is not the original: lines missing %s" % (set(LINES) - done))
    for one, two in PAIRS:
        a, b = apt_movie.placement(movie.movie, one), apt_movie.placement(movie.movie, two)
        for at, size in FIELDS:
            first = data[a + at:a + at + size]
            data[a + at:a + at + size] = data[b + at:b + at + size]
            data[b + at:b + at + size] = first
    movie.screen.save(dest)


def carousel(source, dest):
    movie = Movie(source)
    for name in ("mcToggleLeft", "mcToggleRight"):
        sprite = movie.movie.u32(apt_movie.placement(movie.movie, name) + 8)
        frames = movie.placed(sprite)          # L1, L2, LB, LT (or the R ones)
        for ps, xbox in ((0, 2), (1, 3)):
            struct.pack_into(">I", movie.screen.apt, frames[xbox][1], frames[ps][0])
    movie.screen.save(dest)


def helpbar(source, dest):
    # Only the first 12 icons (d-pad to Start) have PlayStation art with a picture behind it.
    movie = Movie(source)
    icons = [c for who, c, _body in movie.movie.places if who == "mcIcon"]
    xbox, ps = movie.placed(icons[0]), movie.placed(icons[1])
    if len(xbox) != len(ps):
        sys.exit("the two icon sprites of the help bar do not match")
    for (_old, where), (new, _from) in zip(xbox[:12], ps[:12]):
        struct.pack_into(">I", movie.screen.apt, where, new)
    movie.screen.save(dest)


def main(source, dest):
    for name, work in ((CONTROLS, controls), (CAROUSEL, carousel), (HELPBAR, helpbar)):
        out = os.path.join(dest, name)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        work(os.path.join(source, name), out)
        print(out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
