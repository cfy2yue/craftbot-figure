"""One illustrative realization of local alignment in a synthetic school.

Coordinates are complex numbers with y increasing upward. Distances are
in model units. The initial seed and focal ID were selected for a legible
turn and visible neighbors. This single trace does not estimate an effect.
"""
import csv
from math import atan2, cos, degrees, sin, tau
from pathlib import Path
from random import Random

import ink
from ink import INK, SUB, TEAL, CLAY, LINE, txt, circle, path, group, arrow, num

W, H = 14, 9
N, RADIUS, SPEED = 64, 2, 0.26
STEPS = 12
SEED, FOCAL = 1771, 41  # Fish IDs start at zero.
WATER, FISH = "#EFF7F6", "#125E77"


def initial(seed):
    """Equal speed, random headings, rejection sampling to space the fish."""
    rng = Random(seed)
    pos = []
    while len(pos) < N:
        z = complex(W*rng.random(), H*rng.random())
        if all(separation(z, p) >= 0.96 for p in pos):
            pos.append(z)
    angles = [tau*rng.random() for _ in pos]
    return pos, [complex(cos(a), sin(a)) for a in angles]


def separation(a, b):
    x, y = abs(a.real - b.real), abs(a.imag - b.imag)
    return abs(complex(min(x, W-x), min(y, H-y)))


def local_groups(pos):
    # Periodic boundaries; exclude the focal fish from its neighborhood.
    groups = [[] for _ in pos]
    for i, a in enumerate(pos):
        for j in range(i):
            if separation(a, pos[j]) <= RADIUS:
                groups[i].append(j)
                groups[j].append(i)
    return groups


def simulate(seed=SEED):
    """Synchronous updates with a fixed speed and periodic boundaries.

    The normalized sum of neighboring unit vectors is the circular mean
    direction. Keep the last heading if the set is empty or cancels.
    """
    states = [initial(seed)]
    for _ in range(STEPS):
        pos, heading = states[-1]
        directions = []
        for i, neighbors in enumerate(local_groups(pos)):
            v = sum(heading[j] for j in neighbors)
            directions.append(v / abs(v) if abs(v) > 1e-12 else heading[i])
        moved = [z + SPEED*v for z, v in zip(pos, directions)]
        states.append(([complex(z.real % W, z.imag % H) for z in moved], directions))
    return states


def order(state):
    """Mean resultant length. 1 denotes a common heading."""
    return abs(sum(state[1])) / len(state[1])


def write_data(dest, states):
    """Save every input to both snapshots and to the alignment series."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "states.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(("step", "fish_id", "focal", "x", "y", "ux", "uy"))
        for step, (pos, directions) in enumerate(states):
            for i, (z, v) in enumerate(zip(pos, directions)):
                writer.writerow((step, i, int(i == FOCAL), z.real, z.imag, v.real, v.imag))
    with (dest / "alignment.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(("step", "alignment"))
        writer.writerows((k, order(state)) for k, state in enumerate(states))


def direction(v):
    """SVG y-axis points down, unlike model y."""
    return -degrees(atan2(v.imag, v.real))


def fish(key, x, y, heading, length, focal=False, clear_edge=False, muted=False):
    """A dorsal profile. Paired fins trail the head, the forked tail the body."""
    body, flank, shade = (("#CF5727", "#F69B55", "#893212") if focal else
                           ("#166078", "#52A7A4", "#0B415C"))
    if muted:
        body, flank, shade = "#779DA8", "#A8C8C7", "#648894"
    parts = [
        path("M6 -9 Q-9 -26 -15 -22 L-10 -9 M6 9 Q-9 26 -15 22 L-10 9",
             "none", 0, shade),
        path("M-30 0 Q-47 -9 -50 -16 Q-50 -5 -44 0 Q-50 5 -50 16 Q-47 9 -30 0Z",
             "none", 0, body),
        path("M50 0 C44 -13 24 -17 8 -16 C-10 -15 -22 -5 -39 -2 V2 "
             "C-22 5 -10 15 8 16 C24 17 44 13 50 0Z", "none", 0, body),
        path("M-37 -1 C-17 -3 7 -21 35 -9 C-1 -12 -14 1 -37 -1Z",
             "none", 0, flank),
        path("M-34 1 C-17 1 20 16 40 8 C9 25 -8 5 -34 1Z",
             "none", 0, shade)]
    if length > 40:
        parts.extend((
            path("M-12 -2 Q3 -5 9 -1 Q-2 2 -16 0Z", "none", 0, shade),
            path("M27 -12 Q22 -8 21 -2 M27 12 Q22 8 21 2", shade, 1.2),
            path("M-35 0 L-49 -12 M-35 0 L-49 12", flank, 1.4)))
        for row in (-1, 1):
            parts.extend((circle(36, row*8.2, 2.6, "#FFF6DC"),
                          circle(36.5, row*8.2, 1.65, INK)))
    else:
        parts.append(circle(36, 0, 3.8, "white"))
    transform = (f"translate({num(x)} {num(y)}) rotate({num(direction(heading))}) "
                 f"scale({length/100:.5f})")
    # A narrow paper-colored clearance keeps the neighborhood radius
    # from touching the fish that lie close to its edge.
    if clear_edge:
        gap = path("M50 0 C44 -13 24 -17 8 -16 C-10 -15 -22 -5 -39 -2 "
                   "L-50 -16 L-44 0 L-50 16 L-39 2 C-22 5 -10 15 8 16 "
                   "C24 17 44 13 50 0 Z", "white", 380/length)
        parts.insert(0, gap)
    return group(key, *parts, transform=transform)


def center(x,y,s,size=20,color=INK,weight=400):
    return txt(x,y,s,size,color,weight,"middle")


def xy(z, x, y, scale):
    return x + z.real*scale, y - z.imag*scale


def neighborhood(states, cx=234, cy=284, r=185):
    pos, heading = states[0]
    origin = pos[FOCAL]
    neighbors = local_groups(pos)[FOCAL]
    before, after = heading[FOCAL], states[1][1][FOCAL]
    turn = direction(after/before)
    items = [circle(cx, cy, r, WATER, stroke=TEAL, stroke_width=2,
                    stroke_dasharray="7 6")]
    for k in neighbors + [FOCAL]:
        relative = pos[k] - origin
        p = xy(relative, cx, cy, r/RADIUS)
        items.append(fish(f"neighbor-{k}", *p, heading[k], r*.40, k == FOCAL,
                          clear_edge=abs(relative) > RADIUS*.80))
    ax, ay = xy(before, cx, cy, r*.34)
    bx, by = xy(after, cx, cy, r*.34)
    mx, my = xy((before+after)/abs(before+after),cx,cy,r*.54)
    sweep = int(turn > 0)
    items.extend((path(f"M{num(ax)} {num(ay)} A{num(.34*r)} {num(.34*r)} 0 0 {sweep} "
                       f"{num(bx)} {num(by)}", CLAY, 2.1),
                  path(f"M{num(ax)} {num(ay)} l{num(-before.real*.14*r)} "
                       f"{num(before.imag*.14*r)}",CLAY,2.2),
                  arrow(*xy(after,cx,cy,r*.11), *xy(after,cx,cy,r*.58),CLAY,3.2),
                  center(mx,my+7, f"{abs(turn):.0f}°",22, CLAY,700)))
    return group("local-turn", *items)


def resultant(states,x=108,y=594,scale=85):
    # All six are unit vectors. The new direction is the normalized
    # vector sum, not the arithmetic average of the polar angles.
    p, u = states[0]
    headings = [u[i] for i in local_groups(p)[FOCAL]]
    new = states[1][1][FOCAL]
    vectors = [arrow(x,y,*xy(v,x,y,scale),FISH,2.3) for v in headings]
    vectors.extend((arrow(x,y,*xy(new,x,y,scale),CLAY,4),
                    circle(x,y,4.3,INK),
                    fish("new-heading",*xy(new,x,y,scale*2.58),new,108,True)))
    return group("neighbor-vectors",*vectors)


def local(states):
    neighbors = local_groups(states[0][0])[FOCAL]
    return group("update",
        ink.label(24,39,"a","Local heading update"),
        center(234,79, f"Step 0  ·  {len(neighbors)} neighbors",20,SUB),
        neighborhood(states),
        center(234,505,"Mean direction of neighbors",21,INK,700),
        resultant(states),
        center(317,604,"Step 1",20,CLAY,700))


def school(state, step, x, y, scale):
    pos, headings = state
    shapes = []
    if step == 0:
        shapes.append(circle(*xy(pos[FOCAL],x,y,scale), RADIUS*scale, WATER,
                             stroke=TEAL, stroke_width=2,stroke_dasharray="6 5"))
    shapes.append(circle(*xy(pos[FOCAL],x,y,scale), .59*scale, "#FFF0E4",
                         stroke=CLAY, stroke_width=1.7))
    neighbors = local_groups(pos)[FOCAL]
    for k, z in enumerate(pos):
        shapes.append(fish(f"school-{step}-{k}",*xy(z,x,y,scale),
                           headings[k],scale*.88,k==FOCAL,
                           muted=step == 0 and k != FOCAL and k not in neighbors,
                           clear_edge=step == 0 and abs(abs(z-pos[FOCAL]) - RADIUS) < .5))
    return group(f"snapshot-{step}",*shapes)


def snapshots(states):
    return group("schools",
        ink.label(471,39,"b",f"School of {N} fish in a toy simulation"),
        center(692,79,"Step 0",21,INK,700),
        center(1192,79,f"Step {STEPS}",21,INK,700),
        school(states[0],0,494,369,28.25),
        school(states[-1],STEPS,994,369,28.25),
        arrow(922,244,966,244,SUB,2.7))


def chart(states,x=541,y=644,w=844,h=158):
    def xx(k):
        return x+k*w/STEPS
    def yy(v):
        return y-v*h
    records = [(xx(k),yy(order(s))) for k,s in enumerate(states)]
    marks = []
    for tick in (0,.5,1):
        level=yy(tick)
        marks.append(txt(x-17,level+7,f"{tick:g}",20,SUB,400,"end"))
        if tick:
            marks.append(path(f"M{x} {level} h{w}", LINE, 1.5))
    marks.append(path(f"M{x} {y-h} V{y} h{w}",SUB,2))
    for k in range(0,STEPS+1,2):
        marks.append(path(f"M{num(xx(k))} {y} v7",SUB,2))
        marks.append(center(xx(k),y+31,k,20,SUB))
    marks.append(center(x+w/2,y+60,"Step",21))
    marks.append(path("M"+" L".join(f"{num(a)} {num(b)}" for a,b in records),
                      FISH,3.5))
    for a,b in records:
        marks.append(circle(a,b,5.8,FISH,stroke="white",stroke_width=1.5))
    marks.extend((txt(x+34,records[0][1]+14,f"{order(states[0]):.2f}",21,FISH,700),
                  txt(x+w-5,records[-1][1]+35,f"{order(states[-1]):.2f}",21,FISH,700,"end")))
    return group("alignment-series",*marks)


def build(dest, parts=False):
    states=simulate(SEED)
    if parts:
        write_data(Path(dest)/"shoal", states)
        ink.element(dest, "focal-fish", "Focal fish", fish("focal-fish",0,0,1+0j,160,True),
                    (-94,-60,188,120))
    ink.emit(dest,"shoal","Local heading updates and group alignment in a toy school",
             728,[("update",local(states),(0,0,455,728)),
                  ("school",snapshots(states),(462,0,978,405)),
                  ("alignment",group("series",ink.label(471,444,"c","Group alignment"),
                                     chart(states)),(462,409,978,319))],parts=parts)
