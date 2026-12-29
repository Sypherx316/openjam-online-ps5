"""A careful DXT5 writer (endpoint search per 4x4 block); Pillow's own is much rougher."""
import io
import struct

from PIL import Image

WEIGHT = (2, 4, 1)  # perceived error per channel


def to565(c):
    r, g, b = (max(0.0, min(255.0, v)) for v in c)
    return (round(r * 31 / 255) << 11) | (round(g * 63 / 255) << 5) | round(b * 31 / 255)


def from565(v):
    r, g, b = v >> 11, (v >> 5) & 63, v & 31
    return ((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2))


def evaluate(pixels, weights, c0, c1):
    a, b = from565(c0), from565(c1)
    palette = (a, b, tuple((2 * x + y) / 3 for x, y in zip(a, b)), tuple((x + 2 * y) / 3 for x, y in zip(a, b)))
    total, picks = 0.0, []
    for p, w in zip(pixels, weights):
        errors = [sum(k * (x - y) ** 2 for k, x, y in zip(WEIGHT, p, q)) for q in palette]
        best = min(range(4), key=errors.__getitem__)
        picks.append(best)
        total += errors[best] * w
    return total, picks


def refit(pixels, weights, picks):
    """Least-squares endpoints for a given choice of indices."""
    share = (1.0, 0.0, 2 / 3, 1 / 3)
    aa = ab = bb = 0.0
    ax, bx = [0.0] * 3, [0.0] * 3
    for p, w, i in zip(pixels, weights, picks):
        s, t = share[i], 1 - share[i]
        aa += w * s * s
        ab += w * s * t
        bb += w * t * t
        for k in range(3):
            ax[k] += w * s * p[k]
            bx[k] += w * t * p[k]
    det = aa * bb - ab * ab
    if det < 1e-8:
        return None
    return ([(ax[k] * bb - bx[k] * ab) / det for k in range(3)],
            [(bx[k] * aa - ax[k] * ab) / det for k in range(3)])


def colour_block(pixels, weights):
    total = sum(weights)
    mean = [sum(p[k] * w for p, w in zip(pixels, weights)) / total for k in range(3)]
    axis = [1.0, 1.0, 1.0]
    for _ in range(8):  # principal axis
        nxt = [0.0] * 3
        for p, w in zip(pixels, weights):
            d = [p[k] - mean[k] for k in range(3)]
            dot = sum(x * y for x, y in zip(d, axis)) * w
            for k in range(3):
                nxt[k] += d[k] * dot
        norm = max(abs(v) for v in nxt)
        if norm < 1e-9:
            break
        axis = [v / norm for v in nxt]
    spread = [sum((p[k] - mean[k]) * axis[k] for k in range(3)) for p in pixels]
    length = sum(v * v for v in axis)
    ends = [[mean[k] + axis[k] * t / length for k in range(3)] for t in (max(spread), min(spread))]
    best = None
    for shrink in (0.0, 1 / 16, 1 / 8):
        a = [x + (y - x) * shrink for x, y in zip(ends[0], ends[1])]
        b = [y + (x - y) * shrink for x, y in zip(ends[0], ends[1])]
        c0, c1 = to565(a), to565(b)
        for _ in range(4):
            error, picks = evaluate(pixels, weights, c0, c1)
            if best is None or error < best[0]:
                best = (error, c0, c1, picks)
            fitted = refit(pixels, weights, picks)
            if not fitted:
                break
            c0, c1 = to565(fitted[0]), to565(fitted[1])
    _, c0, c1, picks = best
    if c0 < c1:  # keep the usual order: swapping the ends flips the low index bit
        c0, c1 = c1, c0
        picks = [i ^ 1 for i in picks]
    bits = sum(i << (2 * n) for n, i in enumerate(picks))
    return struct.pack("<HHI", c0, c1, bits)


def alpha_block(values):
    hi, lo = max(values), min(values)
    if hi == lo:
        return struct.pack("<BB", hi, lo) + bytes(6)
    palette = [hi, lo] + [((7 - i) * hi + i * lo) / 7 for i in range(1, 7)]
    bits = 0
    for n, v in enumerate(values):
        bits |= min(range(8), key=lambda i: abs(palette[i] - v)) << (3 * n)
    return struct.pack("<BB", hi, lo) + bits.to_bytes(6, "little")


def encode(image):
    width, height = image.size
    px = image.load()
    out = bytearray()
    for y in range(0, height, 4):
        for x in range(0, width, 4):
            block = [px[x + i, y + j] for j in range(4) for i in range(4)]
            out += alpha_block([p[3] for p in block])
            out += colour_block([p[:3] for p in block], [p[3] / 255 + 0.001 for p in block])
    header = io.BytesIO()
    Image.new("RGBA", (width, height)).save(header, "DDS", pixel_format="DXT5")
    return header.getvalue()[:128] + bytes(out)
