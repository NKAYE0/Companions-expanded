"""Draws the border for a Dragon-Blessed weapon: a thin band of green scales with gold dragon claws
that grip the four corners. frame.py [other file to save]"""
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "Module", "CompanionsExpanded", "GUI", "Textures", "ce_wish_border.png")
WIDTH, HEIGHT = 320, 160
BIG = 6

# Widths in finished pixels: the outer gold edge, the scales and the inner gold edge.
OUTER, BAND, INNER = 2.5, 6, 2
EDGE = OUTER + BAND + INNER
SIZE = (WIDTH * BIG, HEIGHT * BIG)

LIGHT, GOLD, SHADE, RIM = (255, 226, 146), (212, 158, 68), (128, 82, 28), (22, 16, 8)


def curve(points, steps=10):
    """A smooth closed outline. A point with a third value is a sharp corner."""
    out, n = [], len(points)
    for i in range(n):
        p0, p1, p2, p3 = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        a = (0, 0) if len(p1) > 2 else ((p2[0] - p0[0]) / 2, (p2[1] - p0[1]) / 2)
        b = (0, 0) if len(p2) > 2 else ((p3[0] - p1[0]) / 2, (p3[1] - p1[1]) / 2)
        for s in range(steps):
            t = s / steps
            h = (2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2)
            out.append(tuple(h[0] * p1[k] + h[1] * a[k] + h[2] * p2[k] + h[3] * b[k] for k in (0, 1)))
    return out


def shape(points, place=lambda x, y: (x, y)):
    mask = Image.new("L", SIZE, 0)
    ImageDraw.Draw(mask).polygon([tuple(v * BIG for v in place(x, y)) for x, y in curve(points)], fill=255)
    return mask


def moved(mask, x, y):
    return ImageChops.offset(mask, round(x * BIG), round(y * BIG))


def metal(picture, mask, colour=GOLD, light=LIGHT, shade=SHADE, depth=1.1):
    """Lays down a raised piece: a dark rim, then light from the top left and shade at the bottom right."""
    picture.paste(RIM, (0, 0), mask.filter(ImageFilter.MaxFilter(2 * round(.8 * BIG) + 1)))
    picture.paste(colour, (0, 0), mask)
    soft = ImageFilter.GaussianBlur(.5 * BIG)
    lit = ImageChops.subtract(mask, moved(mask, depth, depth)).filter(soft)
    dark = ImageChops.subtract(mask, moved(mask, -depth, -depth)).filter(soft)
    picture.paste(shade, (0, 0), ImageChops.multiply(dark, mask))
    picture.paste(light, (0, 0), ImageChops.multiply(lit, mask))


def scales(step):
    """Overlapping scales in dark green."""
    picture = Image.new("RGB", SIZE, (10, 40, 26))
    draw = ImageDraw.Draw(picture)
    row = 0
    for y in range(SIZE[1] + step, -step, -step // 2):
        for x in range(-step, SIZE[0] + step, step):
            left = x + (step // 2 if row % 2 else 0)
            draw.ellipse((left, y - step, left + step, y), fill=(28, 98, 60), outline=(8, 32, 20), width=max(2, step // 12))
            draw.arc((left + step * .2, y - step * .8, left + step * .8, y - step * .15), 20, 160, fill=(92, 176, 110), width=max(2, step // 9))
        row += 1
    return picture


def ring(outer, inner):
    """The area between two rectangles."""
    mask = Image.new("L", SIZE, 0)
    draw = ImageDraw.Draw(mask)
    for gap, fill in ((outer, 255), (inner, 0)):
        g = round(gap * BIG)
        draw.rectangle((g, g, SIZE[0] - 1 - g, SIZE[1] - 1 - g), fill=fill)
    return mask


def claws(picture, place):
    """Three talons that grip a corner."""
    metal(picture, shape([(0, 0, 1), (19, 0, 1), (15, 6), (8, 8), (6, 15), (0, 19, 1)], place))
    for talon in ([(15, 1), (24, 2), (30, 10, 1), (22, 8), (14, 8)], [(8, 4), (15, 9), (18, 18, 1), (10, 14), (4, 8)], [(1, 15), (2, 24), (10, 30, 1), (8, 22), (8, 14)]):
        metal(picture, shape(talon, place), depth=.9)


frame = Image.new("RGBA", SIZE, (0, 0, 0, 0))
frame.paste(scales(6 * BIG), (0, 0), ring(0, EDGE))
for band in (ring(0, OUTER), ring(EDGE - INNER, EDGE)):
    line = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    metal(line, band, depth=.6)
    frame.paste(line, (0, 0), ImageChops.multiply(line.getchannel("A"), ring(0, EDGE)))
for right in (False, True):
    for low in (False, True):
        claws(frame, lambda x, y: (WIDTH - x if right else x, HEIGHT - y if low else y))
frame.resize((WIDTH, HEIGHT), Image.LANCZOS).save(sys.argv[1] if len(sys.argv) > 1 else OUT)
