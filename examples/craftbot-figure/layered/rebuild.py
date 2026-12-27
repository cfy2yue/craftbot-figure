#!/usr/bin/env python3
"""Reconstruct the 160 mm mixed-media plate from the supplied figure.png.

Python 3.9+    python3 -m pip install Pillow reportlab
Usage         python3 rebuild.py --out review

Run beside figure.png. This is a reconstruction of the finished illustration,
not a model call. No files are downloaded. Existing outputs are never replaced.
The reference proof uses Avenir Next Demi Bold. Fallbacks are Arial,
Liberation Sans, and bundled Vera Bold. You can also provide a bold TrueType
font with --font. The PDF embeds a subset. SVG editors need the font locally.
"""

import argparse
import base64
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

try:
    from PIL import Image, ImageFont
    import reportlab
    from reportlab.lib.colors import HexColor
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
except ImportError as exc:
    raise SystemExit("Install dependencies with python3 -m pip install Pillow reportlab") from exc


WIDTH, HEIGHT = 1921, 819
MM = 160
SCALE = MM * 72 / (25.4 * WIDTH)
# The crop includes the magnification guides and in-art target leader.
# No letters, model arrows or expression tiles are in this rectangle.
ART = (16, 202, 1108, 656)
PAPER, INK, ACCENT = "#fefefe", "#29323a", "#fc390a"
HEADING, LABEL = "#0a2f5c", "#092d69"

# Left and right edges of each column, followed by upper and lower tile colors.
# Separate physical swatches preserve the subtle differences in the painted rows.
COLUMNS = (
    (1180.6, 1277.6, "#7bd7bf", "#7bd6be"),
    (1280.3, 1377.8, "#027471", "#027471"),
    (1380.6, 1476.5, "#24a097", "#27a199"),
    (1479.3, 1578.1, "#fefefe", "#6cddcf"),
    (1581.3, 1678.2, "#016d69", "#016966"),
    (1681.2, 1778.6, "#6ce0ce", "#6de0ce"),
    (1781.7, 1880.5, "#2da59a", "#2da69a"),
)
# Each stroke is an open polyline. The two short arms form an open arrowhead.
CONNECTORS = (
    ("context-input", INK, ((1107, 428.9, 1418.6, 428.9),
                            (1408.4, 420.2, 1418.6, 428.9, 1408.4, 437.5))),
    ("profile-input", INK, ((1530, 360, 1530, 400.7),
                            (1521.3, 390.7, 1530, 400.7, 1538.7, 390.7))),
    ("model-output", INK, ((1530, 448.5, 1530, 491.7),
                           (1521.3, 481.7, 1530, 491.7, 1538.7, 481.7))),
    ("value-leader", ACCENT, ((1530, 604.1, 1530, 664.4),)),
)
# Live labels: id, text, baseline, type size, fill, optical centers of visible
# letters measured in the original 1921-unit frame. One text element per label.
LABELS = (
    ("panel-a", "a", 130.5, 50, HEADING, [65]),
    ("context-heading", "Spatial context", 130.5, 49.5, HEADING,
     [122, 151, 178.5, 202, 217.5, 236, 256.5, 287, 314, 343, 366, 389.5, 416, 440]),
    ("panel-b", "b", 130.1, 50, HEADING, [1193.5]),
    ("profile-heading", "Target cell gene expression", 130, 48.8, HEADING,
     [1247.5, 1270.5, 1294.5, 1315, 1342, 1363.5, 1393.5, 1418, 1436.5, 1448,
      1477.5, 1505.5, 1533.5, 1561, 1597, 1622.5, 1650, 1675, 1696, 1720,
      1742, 1759, 1779, 1807]),
    ("target", "Target cell", 193.2, 35.2, LABEL,
     [839, 855.5, 872.5, 888, 908.5, 924.5, 949, 968, 982.5, 990.5]),
    ("model", "Spatial model", 438.5, 35.7, LABEL,
     [1444, 1465, 1484, 1500, 1511.5, 1525, 1538.5, 1567, 1592.5, 1613.5, 1635, 1649.5]),
    ("tissue", "Tissue schematic", 702.9, 36, LABEL,
     [207, 222, 235, 251.5, 270.5, 291.5, 319.5, 336.5, 356.5, 377, 403,
      428, 445.5, 459, 473.5]),
    ("neighborhood", "Local neighborhood", 702.9, 36, LABEL,
     [752, 770.5, 791.5, 810, 824.5, 847.5, 868, 883, 897.5, 918.5, 940.5,
      962, 980.5, 997.5, 1018, 1040.5, 1062]),
    ("value", "Predicted value", 702.9, 36, LABEL,
     [1417.5, 1435, 1451, 1472.5, 1488.5, 1502.5, 1518, 1535, 1555.5,
      1584, 1602.5, 1616.5, 1631.5, 1651.5]),
)


def typeface(requested):
    bundled = Path(reportlab.__file__).parent / "fonts" / "VeraBd.ttf"
    candidates = [(requested, 0)] if requested else [
        ("Avenir Next.ttc", 2), ("Arial Bold.ttf", 0), ("arialbd.ttf", 0),
        ("LiberationSans-Bold.ttf", 0), (bundled, 0),
    ]
    for name, index in candidates:
        try:
            face = ImageFont.truetype(str(name), 512, index=index)
        except OSError:
            continue
        if index and face.getname() != ("Avenir Next", "Demi Bold"):
            continue
        pdfmetrics.registerFont(TTFont("Labels", str(face.path), subfontIndex=index))
        return face
    raise SystemExit("No suitable font found. Pass --font followed by a bold .ttf file.")


def positions(face, text, size, centers):
    """Match the original letter centers while preserving selectable spaces."""
    if len(centers) != len(text.replace(" ", "")):
        raise ValueError(f"Update letter positions for {text!r}")
    targets = iter(centers)
    xs = []
    for char in text:
        if char == " ":
            xs.append(xs[-1] + pdfmetrics.stringWidth(text[len(xs)-1], "Labels", size))
        else:
            left = face.getbbox(char)[0]
            lo, _, hi, _ = face.getmask(char).getbbox()
            xs.append(next(targets) - (left + (lo + hi) / 2) * size / face.size)
    return xs


def build(source, face):
    with Image.open(source) as original:
        if original.size != (WIDTH, HEIGHT) or original.mode != "RGB":
            raise ValueError("Expected the unscaled 1921 x 819 RGB figure.png.")
        art = original.crop(ART)
    png = BytesIO()
    art.save(png, format="PNG")
    payload = base64.b64encode(png.getvalue()).decode("ascii")
    x, y, _, bottom = ART
    w, h = art.size
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"',
        f'     width="{MM}mm" height="{HEIGHT*MM/WIDTH:.8f}mm" viewBox="0 0 {WIDTH} {HEIGHT}">',
        '  <title>Spatial context and target cell gene expression</title>',
        f'  <rect id="paper" width="{WIDTH}" height="{HEIGHT}" fill="{PAPER}"/>',
        f'  <image id="tissue-art" x="{x}" y="{y}" width="{w}" height="{h}"',
        f'         xlink:href="data:image/png;base64,{payload}"/>',
    ]
    stream = BytesIO()
    pdf = canvas.Canvas(stream, pagesize=(WIDTH*SCALE, HEIGHT*SCALE), invariant=1,
                        initialFontName="Labels")
    pdf.setTitle("Spatial context and target cell gene expression")
    pdf.scale(SCALE, SCALE)
    pdf.setFillColor(HexColor(PAPER))
    pdf.rect(0, 0, WIDTH, HEIGHT, fill=1, stroke=0)
    pdf.drawImage(ImageReader(art), x, HEIGHT-bottom, w, h)
    pdf.setLineWidth(3)

    for row, (group, top, end) in enumerate((("masked", 249, 353.7), ("predicted", 498.8, 604.2))):
        svg.append(f'  <g id="{group}">')
        for col, (start, stop, upper, lower) in enumerate(COLUMNS, 1):
            focal = col == 4
            dashed = focal and row == 0
            fill = (upper, lower)[row]
            inset = 1.5 if focal else 0
            x, y = start + inset, top + inset
            w, h = stop - start - 2*inset, end - top - 2*inset
            border = f' stroke="{ACCENT}" stroke-width="3"' if focal else ""
            if dashed:
                border += ' stroke-dasharray="8.2 3.5" stroke-dashoffset="-2.6"'
            svg.append(f'    <rect id="{group}-{col}" x="{x:g}" y="{y:g}" '
                       f'width="{w:g}" height="{h:g}" rx="9" fill="{fill}"{border}/>')
            pdf.setFillColor(HexColor(fill))
            pdf.setStrokeColor(HexColor(ACCENT))
            if dashed:
                pdf.setDash([8.2, 3.5], 9.1)
            pdf.roundRect(x, HEIGHT-y-h, w, h, 9, fill=1, stroke=int(focal))
            pdf.setDash()
        svg.append("  </g>")

    svg.append('  <g id="flow" fill="none" stroke-width="3">')
    for key, color, strokes in CONNECTORS:
        pdf.setStrokeColor(HexColor(color))
        segments = []
        path = pdf.beginPath()
        for stroke in strokes:
            pairs = list(zip(stroke[::2], stroke[1::2]))
            segments.append("M" + " L".join(f"{u:g} {v:g}" for u,v in pairs))
            path.moveTo(pairs[0][0], HEIGHT-pairs[0][1])
            for u, v in pairs[1:]:
                path.lineTo(u, HEIGHT-v)
        pdf.drawPath(path)
        svg.append(f'    <path id="{key}" stroke="{color}" d="{" ".join(segments)}"/>')
    svg.append("  </g>")

    demi = face.getname() == ("Avenir Next", "Demi Bold")
    weight = 600 if demi else 700
    families = quoteattr(f"{face.getname()[0]}, Arial, Liberation Sans, Helvetica, sans-serif")
    svg.append(f'  <g id="labels" font-family={families} font-weight="{weight}" font-kerning="none">')
    # Wider fallback faces need extra tracking at the same physical size.
    natural = pdfmetrics.stringWidth("Spatial context", "Labels", 49.5)
    stretch = 1 if demi else min(1, 330 / natural)
    transform = "" if demi else f' transform="scale({stretch:.7f} 1)"'
    for key, text, y, size, color, centers in LABELS:
        if demi:
            size *= 1.024
            y -= 0.54
        stroke = (1.18 if color == HEADING else 0.28) if demi else 0
        xs = positions(face, text, size, [c/stretch for c in centers])
        lefts = " ".join(f"{x:.2f}" for x in xs)
        svg.append(f'    <text id="{key}" x="{lefts}"{transform} y="{y:g}" font-size="{size:g}" '
                   f'fill="{color}" stroke="{color}" stroke-width="{stroke}">{escape(text)}</text>')
        run = pdf.beginText(xs[0]*stretch, HEIGHT-y)
        if not demi:
            run.setHorizScale(100*stretch)
        if stroke:
            run.setTextRenderMode(2)
            run.setStrokeColor(HexColor(color))
            pdf.setLineWidth(stroke)
        run.setFont("Labels", size)
        run.setFillColor(HexColor(color))
        for i, char in enumerate(text):
            step = pdfmetrics.stringWidth(char, "Labels", size)
            run.setCharSpace(xs[i+1] - xs[i] - step if i+1 < len(xs) else 0)
            run.textOut(char)
        pdf.drawText(run)

    svg.extend(("  </g>", "</svg>", ""))
    pdf.showPage()
    pdf.save()
    return "\n".join(svg).encode(), stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=Path("rebuild-output"), help="output directory")
    parser.add_argument("--font", type=Path, help="path to a bold TrueType face")
    opts = parser.parse_args()
    source = Path(__file__).with_name("figure.png")
    targets = [opts.out / name for name in ("rebuild.svg", "rebuild.pdf")]
    if not source.is_file():
        parser.error("Place figure.png next to this script.")
    if any(p.exists() or p.is_symlink() for p in targets):
        parser.error("Output exists. Choose a different directory with --out.")
    face = typeface(opts.font)
    data = build(source, face)
    opts.out.mkdir(parents=True, exist_ok=True)
    for path, content in zip(targets, data):
        with path.open("xb") as handle:
            handle.write(content)
        print(path)
    print(f"{MM} mm wide, {WIDTH*25.4/MM:.2f} dpi tissue crop, {' '.join(face.getname())}")


if __name__ == "__main__":
    main()
