"""A synthetic tissue, its local crop and a masked count. No experimental data."""
from math import cos, dist, pi, sin, sqrt
from random import Random
from statistics import mean

from ink import (INK, SUB, CLAY, TEAL, blend, circle, element, emit, group,
                 label, num, path, rect, tag, txt)

NAMES='ABCDEF'
# Clockwise around an arbitrary origin. Nearest-neighbour selection uses centre distances.
FOCUS=[(0.,0.),(-11.,-19.),(10.,-21.),(23.,-1.),(10.,19.),(-13.,21.),(-23.,1.)]
COUNTS=[[6,1,2,0,4,1,2],[0,2,4,1,3,2,None],[1,6,2,3,1,0,4],[2,1,0,5,2,6,1]]
TARGET=1
BASELINE=mean(COUNTS[TARGET][:-1])


def centres():
    rng=Random(911)
    points=FOCUS[:]
    for j in range(-11,12):
        for i in range(-13,12):
            x=i*21.5+(j%2)*10.75+rng.uniform(-4.6,4.6)
            y=j*18.7+rng.uniform(-4,4)
            if (x/254)**2+(y/205)**2>1.05+.10*sin(x/35)+.09*sin(y/22):
                continue
            if min(dist((x,y),p) for p in FOCUS)<16.4:
                continue
            if any(((x-u)/a)**2+((y-v)/b)**2<1 for u,v,a,b in
                   [(-105,58,40,28),(-158,-68,22,33),(86,-88,34,34),(107,111,21,30)]):
                continue
            points.append((x,y))
    return points


def boundary(p,points):
    """Clip a small polygon against local perpendicular bisectors."""
    x,y=p
    ring=[(x+15*cos(2*pi*k/12),y+15*sin(2*pi*k/12)) for k in range(12)]
    for u,v in points:
        if (u,v)==p or dist(p,(u,v))>30:
            continue
        def side(z):
            return (z[0]-(x+u)/2)*(u-x)+(z[1]-(v+y)/2)*(v-y)
        out=[]
        for a,b in zip(ring[-1:]+ring[:-1],ring):
            sa,sb=side(a),side(b)
            if (sa<0)!=(sb<0):
                r=sa/(sa-sb)
                out.append((a[0]+(b[0]-a[0])*r,a[1]+(b[1]-a[1])*r))
            if sb<=0:
                out.append(b)
        ring=out
    return ring


def soft_polygon(ring,shrink=.89):
    xy=lambda p: num(p[0]*shrink)+' '+num(p[1]*shrink)
    middle=lambda a,b: ((a[0]+b[0])/2,(a[1]+b[1])/2)
    d='M'+xy(middle(ring[-1],ring[0]))
    for a,b in zip(ring,ring[1:]+ring[:1]):
        d+='Q'+xy(a)+' '+xy(middle(a,b))
    return d+'Z'


def cells():
    points=centres()
    chosen=sorted(range(1,len(points)),key=lambda i:dist(points[0],points[i]))[:6]
    if set(chosen)!=set(range(1,7)):
        raise ValueError('Neighbour identities changed')
    rng=Random(22)
    result=[]
    for i,(x,y) in enumerate(points):
        a=(x+28*sin(y/29)+32*cos(x/32)+32*sin(y/57))/160
        tone=blend('#9277AC','#CE96AC',a+.98) if a<-.12 else blend('#9BB6D1','#649DAB',a)
        local=i<7
        if local:
            tone=CLAY if i==0 else TEAL
        tint=blend(tone,'#FFFFFF',(.57 if i else .53) if local else rng.uniform(.48,.77))
        edge=blend(tone,'#FFFFFF',.07 if local else .38)
        nucleus=(CLAY if i==0 else '#095963') if local else blend(tone,'#0E3150',rng.uniform(.11,.48))
        ring=[(u-x,v-y) for u,v in boundary((x,y),points)]
        membrane=path(soft_polygon(ring,.989),edge,.36 if local else .24,tint)
        core=circle(0,0,4.5 if local else rng.uniform(2.65,4.25),nucleus)
        # Small dots are decorative cell texture, not measured molecules.
        grain=''
        for k in range(5):
            t=2*pi*(k+rng.uniform(-.24,.24))/5
            grain+=circle(6.25*cos(t),6.25*sin(t),rng.uniform(.29,.64),edge)
        if not local:
            body=membrane+grain+core+circle(-1.15,-.82,1.35,blend(nucleus,'#FFFFFF',.32))
        else:
            body=membrane+grain+core
        result.append((i,x,y,tag('g',body,transform=f'translate({num(x)} {num(y)})')))
    return result


def field(items):
    x,y=266,278
    s=.89
    outer=group('section-cells',*[r[3] for r in items],transform=f'translate({x} {y}) scale({s})')
    marks=[label(26,39,'a','Synthetic tissue'),outer]
    marks.append(circle(x,y,36,'none',stroke='white',stroke_width=6.3))
    marks.append(circle(x,y,36,'none',stroke=INK,stroke_width=2.6))
    marks.append(txt(x,529,f'{len(items)} cells',20,SUB,400,'middle'))
    return group('section',*marks)


def zoom(items):
    x,y=699,278
    radius=176
    context=group('selected-cells',*[r[3] for r in items if dist((0,0),r[1:3])<57],
                  transform=f'translate({x} {y}) scale(4.35)')
    # Paint outside the lens first. This also works in SVG viewers that ignore clipPath.
    marks=[context, circle(x,y,radius+70,stroke='#FFFFFF',stroke_width=140),
           label(504,39,'b','Six nearest neighbours')]
    for i,u,v,body in items[:7]:
        marks.append(txt(x+4.35*u,y+4.35*v+7.25,'Q' if i==0 else NAMES[i-1],
                         22,'#FFFFFF',700,'middle'))
    marks.extend([circle(x,y,radius,stroke=INK,stroke_width=2),
                  txt(x,529,'Query cell Q',20,CLAY,700,'middle')])
    return group('neighbours',*marks)


def guides():
    slope=(176-36)/(699-266)
    a=sqrt(1-slope*slope)
    lines=[]
    for sign in (-1,1):
        x=266-36*slope
        y=278+sign*36*a
        u=699-176*slope
        v=278+sign*176*a
        d=f'M{num(x)} {num(y)} L{num(u)} {num(v)}'
        lines.extend([path(d,'#FFFFFF',4),path(d,SUB,1.6,stroke_dasharray='6 6')])
    return group('crop-leaders',*lines)


def counts():
    marks=[label(923,39,'c','Estimating G2 in cell Q')]
    x,y=1022,137
    step=51
    marks.append(txt(x+3*step,y-58,'Cells',20,SUB,400,'middle'))
    for j,k in enumerate(NAMES+'Q'):
        marks.append(txt(x+step*j,y-19,k,21,CLAY if k=='Q' else TEAL,700,'middle'))
    for i,values in enumerate(COUNTS):
        cy=y+step*i
        marks.append(txt(x-41,cy+30,'G'+str(i+1),20,INK,700 if i==TARGET else 400,'end'))
        for j,v in enumerate(values):
            cx=x+step*j
            if v is None:
                marks.extend([rect(cx-22,cy,44,44,'#FCF1E7',4,stroke=CLAY,stroke_width=2.5,
                                   stroke_dasharray='5 4'),txt(cx,cy+31,'?',26,CLAY,700,'middle')])
            else:
                tone=('#F1F6F6','#CADADD','#A3BEC6','#7D9FAA','#4D7988','#286478','#074D62')[v]
                marks.extend([rect(cx-22,cy,44,44,tone,4),
                              txt(cx,cy+29,v,21,'white' if v>=4 else INK,400,'middle')])
    yy=y+step*TARGET-5
    marks.extend([rect(x-27,yy,step*5+54,54,stroke=TEAL,stroke_width=2.5,r=6),
                  txt(1176,385,'G2 mean across A–F',22,TEAL,700,'middle'),
                  txt(1106,421,' + '.join(str(n) for n in COUNTS[TARGET][:-1]),23,SUB,400,'middle'),
                  path('M986 434H1226',SUB,1.9),txt(1106,462,6,23,SUB,400,'middle'),
                  txt(1263,442,'=',25,SUB,400,'middle'),txt(1329,444,f'{BASELINE:g}',35,CLAY,700,'middle'),
                  txt(1176,529,'Predicted count',20,CLAY,700,'middle')])
    return group('counts',*marks)


def build(dest,parts=False):
    items=cells()
    if parts:
        cluster=group('query-and-neighbours',*[r[3] for r in items[:7]],transform='scale(4.35)')
        element(dest,'neighbourhood','Query cell and its six neighbours',cluster,(-180,-180,360,360))
    blocks=[('neighbours',zoom(items),(494,0,412,564)),('section',field(items),(0,0,506,564)),
            ('guides',guides(),(240,88,450,385)),('counts',counts(),(905,0,535,564))]
    emit(dest,'spatial','Estimating a masked count from six nearby cells',564,blocks,parts=parts)
