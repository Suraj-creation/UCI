from pathlib import Path
from html import escape
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'concepts'
OUT.mkdir(exist_ok=True)
INK = '#18181B'

# A: One rounded ribbon. Its internal turn is retained inside a larger turn;
# the free end leaves room for the next experience. 24-unit nominal weight.
A = '''<path fill="{ink}" d="M144 76H120A44 44 0 0 0 76 120V144A44 44 0 0 0 120 188H144A44 44 0 0 0 188 144V72A52 52 0 0 0 136 20H88A68 68 0 0 0 20 88V168A68 68 0 0 0 88 236H168A68 68 0 0 0 236 168V120A12 12 0 0 0 212 120V168A44 44 0 0 1 168 212H88A44 44 0 0 1 44 168V88A44 44 0 0 1 88 44H136A28 28 0 0 1 164 72V144A20 20 0 0 1 144 164H120A20 20 0 0 1 100 144V120A20 20 0 0 1 120 100H144A12 12 0 0 0 144 76Z"/>'''

# B: Two solid structures leave a capital I in the unprinted space. All
# counters are open; 32-unit central stem and 24-unit shoulders survive small use.
B = '''<path fill="{ink}" d="M80 24H88V76H112V180H88V232H80C49.07 232 24 206.93 24 176V80C24 49.07 49.07 24 80 24Z M176 24H168V76H144V180H168V232H176C206.93 232 232 206.93 232 176V80C232 49.07 206.93 24 176 24Z"/>'''

# C: A shared, grounded stem splits into two open trajectories. Each trajectory
# returns once before reaching outward, so the silhouette is a branching fold.
C = '''<path fill="{ink}" d="M104 232V152C104 120 88 104 56 104H24V64H56C86 64 110 73 128 92C146 73 170 64 200 64H232V104H200C168 104 152 120 152 152V232Z M24 24H64V48H24Z M192 24H232V48H192Z"/>'''

CONCEPTS = [
    ('a-continuity', 'Continuity', A, 'An unbroken ribbon keeps its earlier turn as it opens into the next.'),
    ('b-invariant', 'Invariant', B, 'A steady I emerges from the space held between two enduring structures.'),
    ('c-root-and-reach', 'Root & Reach', C, 'One foundation opens into different paths of understanding and creation.'),
]

def svg(title, body, width=256):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 256" '
            f'width="{width}" height="256" role="img" aria-labelledby="title">'
            f'<title id="title">The Inevitable — {escape(title)} logo concept</title>{body}</svg>\n')

font = TTFont(ROOT / 'fonts/Geist-SemiBold.ttf')
glyphs = font.getGlyphSet()
cmap = font.getBestCmap()
units = font['head'].unitsPerEm

def lettering(text, x, baseline, size):
    scale = size / units
    parts = []
    cursor = 0
    # Optical pairing for this exact name; the final logo does not need a font.
    pairs = {'Th': -18, 'In': -10, 'ev': -18, 'vi': -16, 'ta': -20, 'ab': -12}
    for index, char in enumerate(text):
        name = cmap[ord(char)]
        if index: cursor += pairs.get(text[index-1:index+1], 0)
        pen = SVGPathPen(glyphs)
        glyphs[name].draw(pen)
        data = pen.getCommands()
        if data:
            parts.append(f'<path d="{data}" transform="translate({x+cursor*scale:.2f} {baseline}) scale({scale:.6f} {-scale:.6f})"/>')
        cursor += font['hmtx'][name][0] - 12
    return '<g id="wordmark" fill="'+INK+'">'+''.join(parts)+'</g>'

for name, title, geometry, idea in CONCEPTS:
    body = geometry.format(ink=INK)
    (OUT / f'{name}-v1.svg').write_text(svg(title, body))
    # Same lettering for all concepts so the first decision concerns the mark.
    lock = '<g id="symbol" transform="translate(8 20) scale(.83)">'+body+'</g>'
    lock += lettering('The', 270, 93, 52)
    lock += lettering('Inevitable', 268, 180, 104)
    (OUT / f'{name}-lockup-v1.svg').write_text(svg(title, lock, 790))

print("Created three SVG concepts and outlined exploratory lockups.")
