"""PDF 전 쪽을 PNG로. python pagecrop.py <pdf> <폴더> [dpi]"""
import pymupdf,sys,os
d=pymupdf.open(sys.argv[1]); o=sys.argv[2]; os.makedirs(o,exist_ok=True); dpi=int(sys.argv[3]) if len(sys.argv)>3 else 110
for i,p in enumerate(d): 
    w=[x for x in p.get_text('words') if x[1]>790 and x[0]>1050 and x[4].isdigit()]
    p.get_pixmap(dpi=dpi).save(f'{o}/p_{w[0][4] if w else i}.png')
print(len(d))
