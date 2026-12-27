"""Illustrative, fully specified retrieval episode, not a measured benchmark."""
import ink
from ink import INK, SUB, TEAL, CLAY, txt, rect, circle, path, poly, group, arrow

# Each ordered tuple is one batch returned by the archive, in reading order.
TARGET = {"disk", "triangle"}
BATCHES = ((("D04", {"disk"}), ("D09", {"triangle"})), (("D17", {"disk", "triangle"}),))
HELD_OUT_ID = "D17"
PAPER, EDGE = "#EEF4F6", "#6E8B9B"


def center(x, y, s, size=20, color=INK, weight=400):
    return txt(x, y, s, size, color, weight, "middle")


def marks(contains, radius=21):
    """Draw the same glyphs at the query and in every returned record."""
    drawing = []
    if "disk" in contains:
        drawing.append(circle(-1.26 * radius if "triangle" in contains else 0,
                              0, radius, TEAL))
    if "triangle" in contains:
        x = 1.28 * radius if "disk" in contains else 0
        drawing.append(poly([(x, -1.15*radius), (x-1.15*radius, radius),
                             (x+1.15*radius, radius)], CLAY))
    return "".join(drawing)


def record(x, key, symbols):
    full = TARGET <= symbols
    edge = TEAL if full else EDGE
    return group("file-" + key,
        path("M-59 -73 H34 L59 -48 V73 H-59 Z", edge, 2.4, "white"),
        path("M34 -73 V-48 H59 Z", edge, 2, "#C0E1DF" if full else "#C6D8DF"),
        group("marks-" + key, marks(symbols), transform="translate(0 -12)"),
        rect(-58, 33, 116, 39, "#D8EEEB" if full else PAPER),
        path("M-59 33 H59", edge, 1.8),
        center(0, 61, key, 24, INK, 700),
        transform=f"translate({x} 342)")


def archive(x, y):
    # Make the staggered paper edges echo the records, with a folder lip
    # in front of the pages and a second tab behind them.
    return group("archive",
        path("M-66 56 V-45 Q-66 -49 -62 -49 H-36 L-27 -38 H53 V56 Z",
             SUB, 2.1, "#AFCAD5"),
        path("M-53 41 L-51 -61 L29 -67 L49 -49 L52 41 Z", EDGE, 1.9, PAPER),
        path("M29 -67 L31 -48 L49 -49 Z", EDGE, 1.9, "#C6D8DF"),
        path("M-44 34 L-39 -52 L40 -48 L58 -28 L54 34 Z", EDGE, 1.9, "white"),
        path("M40 -48 L39 -29 L58 -28 Z", EDGE, 1.9, "#C6D8DF"),
        path("M-66 56 L-56 -16 H18 L28 -27 H68 L57 56 Z", SUB, 2.1, "#DCEAF0"),
        path("M-65 55 L-55 -15 H-50 L-60 55 Z", "none", 0, "#ADC7D1"),
        rect(-22, 4, 48, 19, "white", 2, stroke=EDGE, stroke_width=1.8),
        path("M-12 13 H16", EDGE, 2),
        transform=f"translate({x} {y})")


def trace():
    body = [ink.label(25, 39, "a", "Search trace in a synthetic archive"),
            txt(26, 158, "Agent", 22, INK, 700),
            txt(26, 350, "Tool", 22, INK, 700),
            center(205, 93, "Find one record", 21),
            center(205, 119, "with both marks", 21),
            group("target", marks(TARGET, 24), transform="translate(205 163)"),
            archive(205, 342), center(205, 462, "Archive", 20, SUB),
            path("M282 155 H310 Q335 155 335 180", INK, 2.5)]
    # Unroll the two exchanges so the observation that precedes each action
    # can be inspected independently. Only tool returns point back up.
    for i, (left, right, centers) in enumerate(((335, 668, (450, 583)), (748, 995, (873,)))):
        response = BATCHES[i]
        hits = [key for key, symbols in response if TARGET <= symbols]
        state = "Both marks" if hits else "No match"
        # Leave real gaps in the strokes so
        # editing a label does not reveal a hidden line behind it.
        request = f"M{left} 180"
        reply = ""
        if i == 0:
            request += f" V210 M{left} 244"
            reply = path(f"M{right} 323 V244", TEAL, 2.8)
            body.extend((center(left, 234, "Read"), center(right, 234, "Return", 20, TEAL)))
        else:
            request += f" V210 M{left} 244"
            body.append(center(left, 234, "Next"))
        body.append(group("batch-" + str(i+1),
            path(request + f" V319 Q{left} 342 {left+23} 342", INK, 2.5),
            arrow(left+23, 342, centers[0]-65, 342),
            *(record(x, k, s) for x, (k, s) in zip(centers, response)),
            path(f"M{centers[-1]+66} 342 H{right-19} Q{right} 342 {right} 323", TEAL, 2.8),
            reply + arrow(right, 210 if i == 0 else 323, right, 162, TEAL, 2.8),
            circle(right, 155, 5, TEAL),
            center(right, 130, state, 21, INK, 700)))
    body += [path("M673 155 H723 Q748 155 748 180", INK, 2.5),
             path("M391 424 V432 H642 V424", EDGE, 1.8),
             center(516, 462, "First batch", 20, SUB),
             center(873, 462, "Next batch", 20, SUB)]
    submitted, = hits  # The second batch has one qualifying record.
    return group("interaction", *body), submitted


def scoring(submitted):
    verdict = "Exact match" if submitted == HELD_OUT_ID else "Mismatch"
    return group("private-evaluation",
        ink.label(1091, 39, "b", "Independent scoring"),
        path("M1073 20 V135 M1073 175 V480", EDGE, 2, stroke_dasharray="6 7"),
        arrow(1000, 155, 1137, 155),
        center(1188, 119, "Submitted ID", 20, SUB),
        center(1188, 166, submitted, 36, INK, 700),
        path("M1188 184 V298 Q1188 318 1208 318 H1255", INK, 2.5),
        center(1322, 211, "Held-out ID", 20, SUB),
        center(1322, 254, HELD_OUT_ID, 36, INK, 700),
        path("M1322 272 V298 Q1322 318 1302 318 H1255", INK, 2.5),
        circle(1255, 318, 5, INK),
        arrow(1255, 318, 1255, 360),
        center(1255, 396, verdict, 28, TEAL, 700),
        center(1255, 462, "Scorer reads key after submission", 20, SUB))


def build(dest, parts=False):
    interaction, submitted = trace()
    if parts:
        ink.element(dest, "archive", "Archive", archive(0, 0), (-80, -80, 160, 156))
        for batch in BATCHES:
            for key, symbols in batch:
                ink.element(dest, key, "Synthetic record " + key, record(0, key, symbols),
                            (-70, 258, 140, 168))
    ink.emit(dest, "harness", "Synthetic retrieval episode with a held-out answer key",
             500, [("trace", interaction, (0, 0, 1068, 500)),
                   ("scoring", scoring(submitted), (980, 0, 460, 500))], parts=parts)
