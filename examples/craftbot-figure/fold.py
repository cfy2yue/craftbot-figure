"""An illustrative ribbon and an exact distance map from the same C-alpha data."""
import csv
from math import cos, dist, floor, radians, sin, sqrt
from pathlib import Path

from ink import (INK, SUB, CLAY, LINE, blend, circle, element, emit, group, label, num,
                 path, poly, rect, svg, tag, txt)

DATA = Path(__file__).with_name('1ubq-ca.csv')
AA = dict(zip('ALA ARG ASN ASP CYS GLN GLU GLY HIS ILE LEU LYS MET PHE PRO SER THR TRP TYR VAL'.split(),
              'ARNDCQEGHILKMFPSTWYV'))
with DATA.open(encoding='utf-8') as stream:
    rows = list(csv.reader(stream))[1:]
XYZ = {int(i): tuple(map(float, pos)) for i, code, *pos in rows}
SEQ = ''.join(AA[r[1]] for r in rows)
I,J = 5,67
D = dist(XYZ[I],XYZ[J])
# Secondary-structure intervals from 1UBQ HELIX / SHEET records, chain A.
STRANDS = [(1,7),(10,17),(40,45),(48,50),(64,72)]
HELICES = [(23,34),(56,59)]


def add(*vs):
    return tuple(sum(e) for e in zip(*vs))


def mul(v,s):
    return tuple(x*s for x in v)


def sub(a,b):
    return add(a,mul(b,-1))


def unit(v):
    return mul(v,1/max(sqrt(dot(v,v)),1e-12))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    x,y,z=a
    l,m,n=b
    return y*n-z*m,z*l-x*n,x*m-y*l


def camera(az,el,roll):
    a,b,c=map(radians,(az,el,roll))
    look=(cos(a)*cos(b),sin(a)*cos(b),sin(b))
    horiz=(-sin(a),cos(a),0)
    up=cross(look,horiz)
    right=add(mul(horiz,cos(c)),mul(up,sin(c)))
    down=cross(right,look)
    return {i:tuple(dot(v,p) for v in (right,down,look)) for i,p in XYZ.items()}


def curve(coords,t):
    i=floor(t)
    f=t-i
    w=[(1-f)**3,4-6*f*f+3*f**3,1+3*f+3*f*f-3*f**3,f**3]
    return add(*(mul(coords[min(76,max(1,i+j-1))],s/6) for j,s in enumerate(w)))


def ribbon(az,el,roll,box):
    """Smooth the trace for presentation only. Never take measurements from this surface."""
    P=camera(az,el,roll)
    x,y,w,h=box
    lo,hi=[tuple(q(v) for v in zip(*P.values())) for q in [min,max]]
    sc=min(w/(hi[0]-lo[0]),h/(hi[1]-lo[1]))
    mid=mul(add(lo,hi),.5)

    def proj(p):
        return (x+w/2+sc*(p[0]-mid[0]),y+h/2+sc*(p[1]-mid[1]))

    envelope = [curve(P, k/2) for k in range(2,153)]

    def col(p,tone,base):
        depth=(p[2]-lo[2])/(hi[2]-lo[2])
        # Soften projected shadows to hint at depth without encoding a measured property.
        d2=min(((v[0]-p[0])**2+(v[1]-p[1])**2 + max(0,3.3+p[2]-v[2])**2*1.25
                for v in envelope if v[2]>p[2]),default=123)
        shaded=blend(blend(base,'#E7FFFF',tone),'#D0E6EF',.31*(1-depth))
        return blend(shaded,'#03263E',.58*max(0,1-d2/12.25)**2)

    primitives=[]
    light=unit((-.48,-.86,.45))
    sheets=[i for a,b in STRANDS for i in range(a,b+1)]
    smooth={i:curve(P,i) for i in P}
    for a,b in STRANDS:
        for i in range(a,b+1):
            P[i]=add(mul(P[i],.32),mul(smooth[i],.68))

    def strip(t,previous):
        p=curve(P,t)
        along=unit(sub(curve(P,t+.08),curve(P,t-.08)))
        span=next(((a,b) for a,b in STRANDS if a-.28<=t<=b+.46),None)
        helix=next(((a,b) for a,b in HELICES if a-.35<=t<=b+.4),None)
        if span:
            a,b=span
            # Across the sheet, project a nearby strand direction normal to the trace.
            near=sorted((dist(p,P[k]),k) for k in sheets if not a<=k<=b and abs(k-t)>2)
            reference=previous or unit(sub(P[near[0][1]],p))
            directions=[]
            for d,k in near:
                if d>10: break
                v=unit(sub(P[k],p))
                directions.append(mul(v,dot(v,reference)/d**5))
            n=unit(add(*directions)) if directions else reference
            if previous: n=unit(add(mul(previous,.94),mul(n,.06)))
            width=min(1.07,.26+(t-a+.28)*1.25) if t<b-.84 else max(.06,1.80*(b+.46-t)/1.30)
            base='#0E5168'
        elif helix:
            a,b=helix
            n=unit(sub(curve(P,min(b+.35,t+1.78)),curve(P,max(a-.35,t-1.78))))
            width=1.12 * min(1,(t-a+.36)*1.6,(b+.41-t)*1.6)+.16
            base='#10355B'
        else:
            n=unit(cross((0,0,1),along))
            width=.25
            base='#247384'
        n=unit(sub(n,mul(along,dot(n,along))))
        normal=unit(cross(along,n))
        if normal[2]<0: normal=mul(normal,-1)
        f=max(0,dot(normal,light))
        tint=.65*f**1.55+.07*abs(normal[2])
        if not span and not helix: tint=.34
        if span or helix: width=max(width,.12)
        pts=[proj(add(p,mul(n,q*width))) for q in (-1,1)]
        return p,n,pts,col(p,tint,base),col(p,0,base),bool(span or helix)

    last=None
    steps=32
    for k in range(75*steps+1):
        cur=strip(1+k/steps,last[1] if last and last[5] else None)
        p,n,pts,color,edge,flat=cur
        if last:
            l,ln,lp,_,_,was_flat=last
            if dot(n,ln)<0:
                lp=lp[::-1]
            z=(p[2]+l[2])/2
            if flat or was_flat:
                face=poly([lp[0],pts[0],pts[1],lp[1]],color,stroke=color,stroke_width=.8)
                for e in range(2):
                    shade=blend(edge,'#FFFFFF',.35) if e else edge
                    face+=poly([lp[e],pts[e]],shade,stroke=shade,stroke_width=.9)
            else:
                start,end=proj(l),proj(p)
                face=''
                for offset,weight,tone in [(0,.53,blend(color,'#043455',.32)),(1,.45,color),
                                           (2,.27,blend(color,'#C0F3F3',.27))]:
                    d='M'+' '.join(num(q-offset*.61) for q in start)+'L'+' '.join(num(q-offset*.61) for q in end)
                    primitives.append((z+offset*.58,path(d,tone,sc*weight)))
            if face:
                primitives.append((z,face))
        last=cur
    diagram=''.join(item for depth,item in sorted(primitives))
    return diagram,{i: proj(v) for i,v in camera(az,el,roll).items()}


RAMP=['#0A2C4B','#125876','#288B9A','#79BCBB','#BDDAD5','#E1ECE6','#F6F6EC']


def color(d):
    t=min(.999999,max(0,d/40))*(len(RAMP)-1)
    return blend(RAMP[int(t)],RAMP[int(t)+1],t%1)


def structure(body,coords):
    x,y=coords[I]
    u,v=coords[J]
    ink=[label(26,38,'a','Ubiquitin structure'),txt(60,70,'1UBQ, chain A',19,SUB),body]
    for i,off in [(J,-1),(I,1)]:
        px,py=coords[i]
        dy = 113 if i==J else 78
        line=f'M{num(px)} {num(py)} l{off*54} -{dy} h{off*121}'
        ink.extend([path(line,'white',6),path(line,CLAY,2.3),
                    txt(px+off*182,py-dy+7,rows[i-1][1].title()+str(i),23,CLAY,700,
                        'end' if off<0 else 'start')])
    d=f'M{num(x)} {num(y)} L{num(u)} {num(v)}'
    ink.extend([path(d,'white',7),path(d,CLAY,3.1,stroke_dasharray='5 6')])
    for px,py in [(x,y),(u,v)]:
        ink.append(circle(px,py,12,CLAY,stroke='#ffffff',stroke_width=3))
        for t in range(16):
            c=blend('#B4350D','#FFCA7D',(t/15)**1.5)
            ink.append(circle(px-.24*t,py-.29*t,11.9-.68*t,c))
    ink.extend([txt(401,103,f'{D:.2f} Å',31,CLAY,700,'middle'),
                txt(401,132,'Cα distance',20,SUB,400,'middle'),
                path('M401 148 V250','white',5),path('M401 148 V250',CLAY,1.5)])
    return group('protein',*ink)


def matrix():
    x,y=814,91
    step=6
    size=step*len(XYZ)
    pos=lambda i: (i-.5)*step
    marks=[label(719,38,'b','Cα distance map'),txt(x+size/2,63,'Residue j',20,SUB,400,'middle')]
    marks.append(txt(0,0,'Residue i',20,SUB,400,'middle',transform=f'translate({x-60},314) rotate(-90)'))
    # Group equal-colour cells and overlay a single marker for the symmetric pair.
    paint={}
    for i,a in XYZ.items():
        for j,b in XYZ.items():
            c=color(dist(a,b))
            paint.setdefault(c,[]).append(f'M{num(x+(j-1)*step)} {num(y+(i-1)*step)}h6v6h-6z')
    marks.append(group('pairwise-distances',*[tag('path',fill=c,stroke=c,stroke_width=.46,d=''.join(ds)) for c,ds in paint.items()],
                       shape_rendering='crispEdges'))
    marks.append(rect(x,y,size,size,stroke=SUB,stroke_width=1.2))
    for i in (1,20,40,60,76):
        h=pos(i)
        marks.extend([path(f'M{x+h} {y+size}v7',SUB,1.4),txt(x+h,y+size+29,i,21,SUB,400,'middle'),
                      path(f'M{x-7} {y+h}h7',SUB,1.4),txt(x-12,y+h+6,i,21,SUB,400,'end')])
    px,py=x+pos(J),y+pos(I)
    marks.extend([circle(px,py,7,stroke='#ffffff',stroke_width=4.7),
                  circle(px,py,7,stroke=CLAY,stroke_width=2.5)])
    marks.extend([path(f'M{px} {py-9} V72',CLAY,1.8),txt(px,62,'Leu67',20,CLAY,700,'middle'),
                  path(f'M{px+9} {py}H1284',CLAY,1.8),txt(1291,py+7,'Val5',20,CLAY,700)])
    marks.append(txt(1328,169,'Å',21,SUB,700,'middle'))
    for i in range(140):
        marks.append(rect(1316,178+2*i,23,2.6,color(i*40/139)))
    marks.append(rect(1316,178,23,280,stroke=LINE,stroke_width=1))
    for t in [0,10,20,30,40]:
        marks.extend([path(f'M1339 {178+t*7}h6',SUB,1.5),txt(1352,185+t*7,t,21,SUB)])
    return group('distance-map',*marks)


def strip():
    x=lambda i: 48+(i-1)*17.9
    pieces=[label(26,618,'c','Sequence position (76 residues)')]
    for i,aa in enumerate(SEQ,1):
        filled=i in (I,J)
        if filled: pieces.append(rect(x(i)-10,663,20,31,CLAY,3))
        pieces.append(txt(x(i),686,aa,19,'white' if filled else INK,700 if filled else 400,'middle'))
        if i in [1,I,20,40,60,J,76]:
            pieces.extend([txt(x(i),719,i,19,CLAY if filled else SUB,700 if filled else 400,'middle')])
    left,right=x(I),x(J)
    mid=(left+right)/2
    pieces.extend([path(f'M{left} 657v-13H{mid-119} M{right} 657v-13H{mid+119}',CLAY,1.8),
                   txt(mid,651,f'{J-I} positions apart',24,CLAY,700,'middle')])
    return group('sequence',*pieces)


def build(dest,parts=False):
    geometry,coords=ribbon(-10,60,-40,(60,103,635,437))
    body=group('ribbon',geometry)
    if parts:
        element(dest,'ubiquitin','Ubiquitin, 1UBQ chain A',body,(80,80,590,480))
    blocks=[('structure',structure(body,coords),(0,0,710,570)),
            ('distances',matrix(),(710,0,710,590)),
            ('sequence',strip(),(0,577,1440,167))]
    emit(dest,'fold','One residue pair in ubiquitin',744,blocks,parts=parts)

    # Reflow, keeping the original type size. Replace the sequence text with a ruler.
    ruler=[label(26,1199,'c','Sequence position (76 residues)')]
    x=lambda i: 51+(i-1)*8.1
    for i in range(1,77):
        tone=CLAY if i in (I,J) else '#7195A3'
        ruler.append(rect(x(i)-2,1263,4,25 if i in (I,J) else 15,tone,1))
        if i in (I,J):
            ruler.append(txt(x(i),1314,rows[i-1][1].title()+str(i),21,CLAY,700,'middle'))
    ruler.extend([path(f'M{x(I)} 1253v-14H226 M{x(J)} 1253v-14H460',CLAY,1.8),
                  txt(343,1246,f'{J-I} positions apart',24,CLAY,700,'middle')])
    single=(blocks[0][1]+tag('g',blocks[1][1],transform='translate(-693,573)')+group('ruler',*ruler))
    (Path(dest)/'fold-narrow.svg').write_text(svg('Ubiquitin, one-column edition',712,1344,single),encoding='utf-8')
