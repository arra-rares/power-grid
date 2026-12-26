"""Builds assets/fonts/PowerGridDigits.ttf: digits drawn after the original cards.

Only needed when the digit shapes change. Requires `pip install fonttools`.
Shapes use a 1000-unit tall box, y pointing down; a third value rounds that corner.
"""
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen


def box(x0, y0, x1, y1, r):
    return [(x0, y0, r), (x1, y0, r), (x1, y1, r), (x0, y1, r)]


# name: (width, outline, counters)
GLYPHS = {
    "zero": (590, box(0, 0, 590, 1000, 130), [box(180, 185, 410, 825, 50)]),
    "one": (350, [(0, 0), (350, 8), (330, 1000), (145, 1000), (162, 155), (5, 150)], []),
    "two": (610, [(20, 300), (20, 0, 110), (585, 0, 130), (585, 440, 60), (225, 800), (610, 800),
                  (610, 1000), (0, 1000), (0, 690, 30), (385, 365), (385, 165, 30),
                  (205, 165, 30), (205, 300)], []),
    "three": (600, [(0, 0), (590, 0), (590, 180), (395, 375), (600, 375, 110), (600, 1000, 130),
                    (0, 1000, 110), (0, 700), (195, 700), (195, 835, 25), (405, 835, 25),
                    (405, 545, 25), (110, 545), (110, 375), (330, 165), (0, 165)], []),
    "four": (630, [(0, 0), (185, 0), (180, 510), (365, 510), (365, 0), (545, 0), (545, 510),
                   (630, 510), (630, 675), (545, 675), (545, 1000), (365, 1000), (365, 675),
                   (0, 675)], []),
    "five": (600, [(20, 0), (590, 0), (590, 165), (205, 165), (205, 250), (600, 250, 130),
                   (600, 1000, 130), (0, 1000, 110), (0, 620), (190, 620), (190, 835, 25),
                   (405, 835, 25), (405, 445, 40), (20, 445)], []),
    "six": (600, [(575, 0), (575, 180), (255, 400), (600, 400, 120), (600, 1000, 130),
                  (0, 1000, 130), (0, 350, 180)], [box(200, 570, 400, 820, 25)]),
    "seven": (610, [(0, 0), (610, 0), (610, 210), (430, 570), (420, 1000), (225, 1000),
                    (235, 530), (395, 165), (0, 165)], []),
    "eight": (600, [(35, 0, 130), (565, 0, 130), (565, 430, 70), (520, 475), (600, 530, 80),
                    (600, 1000, 130), (0, 1000, 130), (0, 530, 80), (80, 475), (35, 430, 70)],
              [box(215, 165, 385, 380, 25), box(200, 585, 400, 825, 25)]),
    "nine": (600, [(0, 0, 130), (600, 0, 130), (600, 1000, 130), (0, 1000, 110), (0, 720),
                   (190, 720), (190, 835, 25), (405, 835, 25), (405, 645), (0, 645, 110)],
             [box(195, 165, 405, 480, 25)]),
    "plus": (520, [(175, 260), (345, 260), (345, 435), (520, 435), (520, 605), (345, 605),
                   (345, 780), (175, 780), (175, 605), (0, 605), (0, 435), (175, 435)], []),
    "hyphen": (380, [(0, 435), (380, 435), (380, 605), (0, 605)], []),
    "percent": (640, [(430, 0), (570, 0), (210, 1000), (70, 1000)], []),
}
DOTS = [box(0, 60, 210, 330, 45), box(430, 670, 640, 940, 45)]  # the two dots of the percent sign
CODES = dict(zip("0123456789+-%", ["zero", "one", "two", "three", "four", "five", "six", "seven",
                                 "eight", "nine", "plus", "hyphen", "percent"]))
SPACING = 250  # room for the thick outline


def draw(pen, points, reverse):
    points = [(x + SPACING // 2, 1000 - y, *r) for x, y, *r in points]
    if reverse:
        points = points[::-1]
    segments = []
    for i, (x, y, *radius) in enumerate(points):
        if not radius:
            segments.append(((x, y), None, (x, y)))
            continue
        ends = []
        for nx, ny, *_ in (points[i - 1], points[(i + 1) % len(points)]):
            length = ((nx - x) ** 2 + (ny - y) ** 2) ** 0.5
            t = min(radius[0], length / 2) / length
            ends.append((round(x + (nx - x) * t), round(y + (ny - y) * t)))
        segments.append((ends[0], (x, y), ends[1]))
    pen.moveTo(segments[0][2])
    for start, control, end in [*segments[1:], segments[0]]:
        pen.lineTo(start)
        if control:
            pen.qCurveTo(control, end)
    pen.closePath()


def main():
    glyphs, metrics = {}, {}
    for name in [".notdef", *GLYPHS]:
        width, outline, counters = GLYPHS.get(name, (400, [], []))
        pen = TTGlyphPen(None)
        if outline:
            draw(pen, outline, False)
        for counter in counters:
            draw(pen, counter, True)
        if name == "percent":
            for dot in DOTS:
                draw(pen, dot, False)
        glyphs[name] = pen.glyph()
        metrics[name] = width + SPACING
    builder = FontBuilder(1000, isTTF=True)
    builder.setupGlyphOrder(list(glyphs))
    builder.setupCharacterMap({ord(char): name for char, name in CODES.items()})
    builder.setupGlyf(glyphs)
    table = builder.font["glyf"]
    builder.setupHorizontalMetrics(
        {n: (w, getattr(table[n], "xMin", 0)) for n, w in metrics.items()})
    builder.setupHorizontalHeader(ascent=1000, descent=-200)
    builder.setupNameTable({"familyName": "Power Grid Digits", "styleName": "Regular"})
    builder.setupOS2(sTypoAscender=1000, usWinAscent=1000, usWinDescent=200)
    builder.setupPost()
    builder.font["head"].created = builder.font["head"].modified = 0
    builder.font.recalcTimestamp = False
    builder.save(Path(__file__).parents[1] / "assets" / "fonts" / "PowerGridDigits.ttf")


if __name__ == "__main__":
    main()
