#!/usr/bin/env python3
"""Compare a figure, previous version and local references at equal physical widths."""
import argparse
import json
import math
from pathlib import Path
import sys

try:
    import pymupdf as pdf
except ImportError:
    raise SystemExit("Install PyMuPDF for PDF/PNG/JPEG proofing: python3 -m pip install 'PyMuPDF>=1.24.4'")

PT_MM = 72 / 25.4


def positive(x):
    x = float(x)
    if not math.isfinite(x) or x <= 0:
        raise argparse.ArgumentTypeError('expected a finite positive value')
    return x


def inspect(source, number, width_mm, floor, dpi_floor):
    """Keep a one-page PDF. Rotated text is measured along its own glyph axes."""
    if source.suffix.lower() not in {'.pdf','.png','.jpg','.jpeg'}:
        raise ValueError(f'Export {source.name} as a tightly cropped PDF, PNG or JPEG first.')
    with pdf.open(source) as original:
        if original.needs_pass or not 1 <= number <= len(original):
            raise ValueError(f'Cannot read page {number} of {source.name}')
        doc = pdf.open()
        if original.is_pdf:
            doc.insert_pdf(original, from_page=number-1, to_page=number-1)
        else:
            img = pdf.open('pdf', original.convert_to_pdf())
            doc.insert_pdf(img)
            img.close()
    if doc.is_pdf and doc[0].first_annot:
        doc.bake()
    p=doc[0]
    if p.rotation:
        # Removing rotation directly can expand a non-origin CropBox.
        rotation=p.rotation
        flat=pdf.open()
        visible=flat.new_page(width=p.rect.width,height=p.rect.height)
        p.set_rotation(0)
        visible.show_pdf_page(visible.rect,doc,0,rotate=-rotation)
        doc.close()
        doc=flat
        p=doc[0]
    scale=width_mm*PT_MM/p.rect.width
    sizes=[]
    small=[]
    for b in p.get_text('dict', flags=pdf.TEXTFLAGS_DICT & ~pdf.TEXT_PRESERVE_IMAGES)['blocks']:
        for line in b.get('lines',[]):
            for span in line['spans']:
                text=span['text'].strip()
                if not text:
                    continue
                pt=span['size']*scale
                sizes.append(pt)
                if floor and round(pt,2) < floor:
                    small.append({'text':text[:90],'pt':round(pt,2),
                                  'xy_mm':[round(v*scale/PT_MM,1) for v in span['bbox'][:2]]})
    images=[]
    for im in p.get_image_info():
        box=pdf.Rect(im['bbox'])
        if box.is_empty or not box.intersects(p.rect):
            continue
        a,b,c,d,_,_=im['transform']
        lengths=[math.hypot(a,b),math.hypot(c,d)]
        if min(lengths)<=0:
            continue
        dpi=min(im['width']/lengths[0],im['height']/lengths[1])*72/scale
        images.append(dpi)
    warn=[]
    if not sizes:
        warn.append('No readable text layer. Review lettering manually.')
    if small:
        warn.append(f'{len(small)} text spans below {floor:g} pt.')
    if dpi_floor and images and round(min(images),1)<dpi_floor:
        warn.append(f'Raster layer below {dpi_floor:g} dpi.')
    nonembedded=set()
    for f in p.get_fonts():
        if f[0] and not doc.extract_font(f[0])[3]:
            nonembedded.add(f[3])
    if nonembedded:
        warn.append('Check fonts without extractable data: '+', '.join(sorted(nonembedded)))
    report=dict(source=source.name,page=number,width_mm=width_mm,
                height_mm=round(p.rect.height*scale/PT_MM,2),
                smallest_pt=round(min(sizes),2) if sizes else None,
                text_spans=len(sizes),small=small,
                image_count=len(images),lowest_dpi=round(min(images),1) if images else None,
                notes=warn)
    return doc,report


def proof(target, folder, width, refs=(), before=None, page=1, floor=None, dpi=None):
    inputs=[('Current',target,page)]
    if before:
        inputs.append(('Before',before,1))
    inputs.extend((f'Reference {i}',ref,1) for i,ref in enumerate(refs,1))
    if folder.exists() and any(folder.iterdir()):
        raise ValueError(f'{folder} is not empty. Choose a new proof directory.')
    checked=[(role,*inspect(f,n,width,floor,dpi)) for role,f,n in inputs]
    folder.mkdir(exist_ok=True,parents=True)
    w=PT_MM*width
    heights=[doc[0].rect.height*w/doc[0].rect.width for _,doc,_ in checked]
    if max(heights)>3200 or w>1600:
        raise ValueError('Proof too large. Supply a cropped figure at publication size.')
    contact=pdf.open()
    # Pair each comparison with the target. Both slots are always exactly width mm.
    for i in range(1,max(2,len(checked))):
        idx=[0,i] if len(checked)>1 else [0]
        stride=max(w+24,122)
        p=contact.new_page(width=max(stride*len(idx)+24,200),height=max(heights[j] for j in idx)+78)
        for k,j in enumerate(idx):
            role,doc,info=checked[j]
            x=24+k*stride
            sz=info['smallest_pt']
            suffix=f'   |   smallest text  {sz:.2f} pt' if sz else '   |   check text manually'
            p.insert_text((x,22),role+f'   /   {width:g} mm'+(suffix if width>=78 else ''),fontsize=8)
            p.show_pdf_page(pdf.Rect(x,34,x+w,34+heights[j]),doc,0)
        p.draw_line((24,p.rect.height-20),(24+20*PT_MM,p.rect.height-20),width=1)
        p.insert_text((88,p.rect.height-17),'20 mm  /  print at 100%',fontsize=8)
    contact.save(folder/'compare.pdf',garbage=4,deflate=True)
    contact.close()
    doc=checked[0][1]
    for name,colorspace,desired in [('color',pdf.csRGB,2000),('gray',pdf.csGRAY,1400),('thumb',pdf.csRGB,410)]:
        zoom=min(desired/doc[0].rect.width,3600/doc[0].rect.height)
        doc[0].get_pixmap(matrix=pdf.Matrix(zoom,zoom),colorspace=colorspace,
                          alpha=False).save(folder/(name+'.png'))
    reports=[]
    for role,doc,info in checked:
        reports.append(dict(role=role,**info))
        doc.close()
    (folder/'metrics.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return reports


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target',type=Path)
    parser.add_argument('--out',required=True,type=Path,help='New or empty output directory')
    parser.add_argument('--page',type=int,default=1,help='One-based target page')
    parser.add_argument('--width-mm',type=positive,required=True)
    parser.add_argument('--min-pt',type=positive)
    parser.add_argument('--min-dpi',type=positive)
    parser.add_argument('--before',type=Path)
    parser.add_argument('--ref',type=Path,action='append',default=[])
    parser.add_argument('--strict',action='store_true',help='Exit 1 for a target warning. References are never graded.')
    args=parser.parse_args()
    try:
        stats=proof(args.target,args.out,args.width_mm,args.ref,args.before,args.page,args.min_pt,args.min_dpi)
    except (RuntimeError,ValueError,OSError) as e:
        parser.error(str(e))
    print(json.dumps([{k:v for k,v in r.items() if k!='small'} for r in stats],ensure_ascii=False,indent=2))
    return int(bool(args.strict and stats[0]['notes']))


if __name__=='__main__':
    sys.exit(main())
