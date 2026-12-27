"""Shared, editable SVG primitives. Units below use eight drawing units per mm."""
from html import escape
import math
from pathlib import Path

INK = '#142E40'
SUB = '#365367'
MUTED = '#587486'
TEAL = '#076D73'
CLAY = '#AF4219'
LINE = '#B0C3CB'


def num(x):
    return f'{x:.2f}'.rstrip('0').rstrip('.') if isinstance(x, float) else str(x)


def tag(name, content='', **attrs):
    pairs = ' '.join(f'{k.replace("_","-")}="{escape(num(v),quote=True)}"'
                     for k, v in attrs.items() if v is not None)
    return f'<{name} {pairs}>{content}</{name}>' if content else f'<{name} {pairs}/>'


def group(key, *items, **kw):
    return tag('g', '\n'.join(items), id=key, **kw)


def txt(x, y, s, size=20, fill=INK, weight=400, anchor='start', **kw):
    return tag('text', escape(str(s)), x=x, y=y, font_size=size, fill=fill,
               font_weight=weight, text_anchor=anchor, **kw)


def label(x, y, letter, title):
    return txt(x, y, letter, 28, INK, 700) + txt(x+33, y, title, 24, INK, 700)


def path(d, stroke=INK, width=2, fill='none', **kw):
    return tag('path', d=d, stroke=stroke, stroke_width=width, fill=fill, **kw)


def rect(x, y, w, h, fill='none', r=0, **kw):
    return tag('rect', x=x, y=y, width=w, height=h, rx=r, fill=fill, **kw)


def circle(x, y, r, fill='none', **kw):
    return tag('circle', cx=x, cy=y, r=r, fill=fill, **kw)


def poly(pts, fill, **kw):
    return tag('polygon', points=' '.join(num(x)+','+num(y) for x,y in pts), fill=fill, **kw)


def arrow(x, y, x2, y2, stroke=INK, width=2.5, **kw):
    theta = math.atan2(y2-y,x2-x)
    c,s = math.cos(theta),math.sin(theta)
    return (path(f'M{x} {y} L{num(x2-5*c)} {num(y2-5*s)}',stroke,width,**kw)
            + poly([(x2,y2),(x2-12*c-5*s,y2-12*s+5*c),(x2-12*c+5*s,y2-12*s-5*c)],stroke))


def blend(c1,c2,a):
    a = min(1,max(0,a))
    return '#' + ''.join('%02x' % round(int(c1[i:i+2],16)*(1-a)+int(c2[i:i+2],16)*a)
                         for i in [1,3,5])


def gradient(key, colors, radial=False, **kw):
    stops=''.join(tag('stop',offset=f'{i/(len(colors)-1):.3f}',stop_color=c)
                  for i,c in enumerate(colors))
    return tag('radialGradient' if radial else 'linearGradient',stops,id=key,**kw)


def svg(title,w,h,content,defs='',vb=None,transparent=False):
    paper='' if transparent else rect(0,0,w,h,'#ffffff')
    return tag('svg',tag('title',escape(title))+tag('defs',defs)+paper+content,
               xmlns='http://www.w3.org/2000/svg',viewBox=vb or f'0 0 {w} {h}',
               width=f'{w/8:g}mm',height=f'{h/8:g}mm',
               font_family='Arial, Helvetica, sans-serif',stroke_linejoin='round',
               stroke_linecap='round',role='img') + '\n'


def element(dest, key, title, body, bbox):
    """Export the same geometry used by the panel, without a background or caption."""
    x,y,w,h=bbox
    f=Path(dest)/'elements'/(key+'.svg')
    f.parent.mkdir(exist_ok=True,parents=True)
    moved=tag('g',body,transform=f'translate({-x} {-y})')
    f.write_text(svg(title,w,h,moved,transparent=True),encoding='utf-8')


def emit(dest, key, title, height, blocks, defs='', parts=False):
    dest=Path(dest)
    dest.mkdir(exist_ok=True,parents=True)
    (dest/(key+'.svg')).write_text(svg(title,1440,height,'\n'.join(b[1] for b in blocks),defs),encoding='utf-8')
    if parts:
        for name,body,bbox in blocks:
            x,y,w,h=bbox
            f=dest/key/(name+'.svg')
            f.parent.mkdir(exist_ok=True,parents=True)
            f.write_text(svg(name,w,h,tag('g',body,transform=f'translate({-x} {-y})'),defs),encoding='utf-8')
