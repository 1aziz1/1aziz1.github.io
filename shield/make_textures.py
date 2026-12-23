"""Draw the shield's relief as a height map, then derive the images the 3D page needs.

Height map -> normal map (how light bends), colour (bronze, green patina in the
hollows, bright worn edges) and roughness / metalness.  Run: python make_textures.py
Needs: numpy, opencv-python, scipy, cairosvg, fonttools and the Noto Sans Phoenician font.
"""
import json
import sys
from pathlib import Path

import cairosvg
import cv2
import numpy as np
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).parent
N = 2048
ICONS = json.loads((HERE / "icons.json").read_text())
# Clockwise from the top, in the same order as the projects in index.html.
PANELS = ["sands-of-time", "hunting-horn", "crested-helmet", "amphora", "soccer-ball", "magnifying-glass"]
HANNIBAL, BARCA = "\U00010907\U0001090D\U00010901\U0001090F\U0001090B", "\U00010901\U00010913\U00010912"
R_PANEL, R_ROUND = 0.650, 0.165       # ring of the six panels, size of each one

y, x = np.mgrid[0:N, 0:N].astype(np.float32)
x, y = (x + 0.5) / N * 2 - 1, (y + 0.5) / N * 2 - 1     # y points down, as in images
r, angle = np.hypot(x, y), np.arctan2(x, -y)            # angle 0 = top, clockwise


def svg(body):
    """Shapes in shield units (-1..1) to a 0..1 mask."""
    text = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 2 2" width="{N}" height="{N}">'
            f'<rect x="-1" y="-1" width="2" height="2" fill="#000"/><g fill="#fff" color="#fff">{body}</g></svg>')
    png = cairosvg.svg2png(bytestring=text.encode())
    return cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255


def raised(mask, width, height):
    """Give a flat shape a rounded, beaten edge `width` wide."""
    d = cv2.distanceTransform((mask > 0.5).astype(np.uint8), cv2.DIST_L2, 5) / (N / 2)
    t = np.clip(d / width, 0, 1)
    return gaussian_filter(np.sqrt(1 - (1 - t) ** 2), 1.6) * height


def ring(centre, width, height):
    """A half-round wire that goes all the way round."""
    t = np.clip(np.abs(r - centre) / width, 0, 1)
    return np.sqrt(1 - t ** 2) * height


def place(body, deg, radius, size):
    s = size / 512
    return (f'<g transform="rotate({deg}) translate(0,{-radius}) scale({s}) translate(-256,-256)">{body}</g>')


def tanit(deg, radius, size):
    """The sign of Tanit, found all over Carthage: triangle, bar and disc."""
    return (f'<g transform="rotate({deg}) translate(0,{-radius}) scale({size})">'
            '<path d="M0 -.12L.62 1H-.62Z"/><path d="M-.72 -.27H.72V-.5H.86V-.1H-.86V-.5H-.72Z"/><circle cy="-.66" r=".3"/></g>')


def inscription(font_file, radius, size):
    """Punic is written right to left, so the letters run anticlockwise."""
    font = TTFont(font_file)
    glyphs, cmap, unit = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm
    out, words = "", [HANNIBAL, BARCA] * 3
    for w, word in enumerate(words):
        start, step = -w * 60, 8.4
        for i, ch in enumerate(word):
            pen = SVGPathPen(glyphs)
            glyph = glyphs[cmap[ord(ch)]]
            glyph.draw(pen)
            deg = start + (len(word) - 1) * step / 2 - i * step
            s = size / unit
            out += (f'<g transform="rotate({deg}) translate(0,{-radius}) scale({s},{-s}) translate({-glyph.width / 2},{-unit * .33})">'
                    f'<path d="{pen.getCommands()}"/></g>')
        a = np.radians(start - 30)
        out += f'<circle cx="{np.sin(a) * radius}" cy="{-np.cos(a) * radius}" r=".008"/>'
    return out


def main(font_file):
    rng = np.random.default_rng(218)                    # 218 BC, the march over the Alps
    h = np.zeros((N, N), np.float32)

    # Hammer marks on the plain metal
    pts = np.full((N, N), 1, np.uint8)
    dots = rng.integers(0, N, (5200, 2))
    pts[dots[:, 1], dots[:, 0]] = 0
    h -= np.clip(1 - cv2.distanceTransform(pts, cv2.DIST_L2, 5) / 20, 0, 1) ** 2 * 0.0012
    h += gaussian_filter(rng.normal(size=(N, N)).astype(np.float32), 38) * 0.05

    # Middle: a sunken field with the elephant
    h -= 0.012 *  (r < 0.292)
    h += raised(svg(place(ICONS["elephant"], 0, -0.005, 0.48)), 0.026, 0.034)
    h += ring(0.305, 0.011, 0.013) + ring(0.352, 0.006, 0.007)
    beads = np.hypot(((angle / (2 * np.pi) * 72) % 1 - 0.5) * 2 * np.pi * 0.329 / 72, r - 0.329)
    h += np.sqrt(np.clip(1 - (beads / 0.0105) ** 2, 0, 1)) * 0.009

    # Six panels with the signs of Tanit between them
    inlay = np.zeros((N, N), np.float32)
    h += ring(0.425, 0.007, 0.009) + ring(0.868, 0.007, 0.009)
    for i, name in enumerate(PANELS):
        a = np.radians(i * 60)
        d = np.hypot(x - np.sin(a) * R_PANEL, y + np.cos(a) * R_PANEL)
        h -= 0.011 / (1 + np.exp((d - R_ROUND + 0.008) * 260))
        h += np.sqrt(np.clip(1 - ((d - R_ROUND) / 0.012) ** 2, 0, 1)) * 0.016
        mask = svg(place(ICONS[name], i * 60, R_PANEL, 0.235))
        inlay = np.maximum(inlay, mask)
        h += raised(mask, 0.013, 0.022)
    signs = "".join(tanit(i * 60 + 30, 0.655, 0.105) for i in range(6))
    h += raised(svg(signs), 0.012, 0.014)

    # Rim: the inscription cut into a flat band, then a twisted rope edge
    h -= gaussian_filter(svg(inscription(font_file, 0.908, 0.066)), 1.5) * 0.011
    rope = np.clip(1 - ((r - 0.966) / 0.021) ** 2, 0, 1)
    h += np.sqrt(rope) * (0.013 + 0.0055 * np.sin(angle * 110 + (r - 0.966) * 150))

    # Old scratches
    cuts = np.zeros((N, N), np.uint8)
    for _ in range(46):
        p, a, l = rng.integers(0, N, 2), rng.uniform(0, np.pi), rng.uniform(40, 260)
        q = (p + l * np.array([np.cos(a), np.sin(a)])).astype(int)
        cv2.line(cuts, tuple(map(int, p)), tuple(map(int, q)), 255, 1, cv2.LINE_AA)
    h -= gaussian_filter(cuts.astype(np.float32) / 255, 0.9) * 0.0022

    # Normal map: the slope of the height
    strength = N / 2 * 1.0
    dx, dy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8 * strength, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8 * strength
    n = np.dstack([-dx, dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)

    # Hollows collect patina, high points are worn bright
    hollow = np.clip((gaussian_filter(h, 26) - h) * 70, 0, 1)
    worn = np.clip((h - gaussian_filter(h, 16)) * 75, 0, 1)
    cloud = gaussian_filter(rng.normal(size=(N, N)).astype(np.float32), 60)
    cloud = (cloud - cloud.min()) / (cloud.max() - cloud.min())
    grain = gaussian_filter(rng.normal(size=(N, N)).astype(np.float32), 1.4)
    green = np.clip(hollow * 1.05 + (cloud - 0.6) * 1.1 + grain * 0.35 * hollow, 0, 0.82) * (1 - worn)
    bronze, bright, patina = np.array([176, 118, 66.]), np.array([246, 190, 112.]), np.array([58, 122, 104.])
    colour = bronze * (0.86 + 0.28 * cloud[..., None])
    colour = colour * (1 - worn[..., None] * .8) + bright * worn[..., None] * .8
    colour = colour * (1 - green[..., None]) + patina * green[..., None]
    colour *= (1 - 0.45 * hollow[..., None])
    silver = np.array([236, 226, 208.])                 # the six symbols are inlaid in silver
    colour = colour * (1 - inlay[..., None]) + silver * inlay[..., None]
    green = green * (1 - inlay)
    rough = np.clip(0.40 - 0.16 * worn + 0.42 * green + 0.05 * grain, 0.16, 1)
    metal = 1 - 0.75 * green

    def save(name, rgb, size, quality):
        img = cv2.resize(np.clip(rgb, 0, 255).astype(np.uint8), (size, size), interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(HERE / name), img[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, quality])

    orm = np.dstack([1 - 0.6 * hollow, rough, metal]) * 255   # red shade, green rough, blue metal
    for size, tag in ((2048, ""), (1024, "-small")):
        save(f"normal{tag}.webp", (n * 0.5 + 0.5) * 255, size, 90)
        save(f"colour{tag}.webp", colour, size, 84)
        save(f"surface{tag}.webp", orm, size, 80)


if __name__ == "__main__":
    main(sys.argv[1])
