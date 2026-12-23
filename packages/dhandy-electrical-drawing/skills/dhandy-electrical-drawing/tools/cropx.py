"""쪽 확대 시트. python cropx.py <pdf> <out.png> 쪽:cx:cy ... (창 300x130 pt, 2.4배, 2열)"""
import sys,io,pymupdf
from PIL import Image,ImageDraw
pdf,out=sys.argv[1:3]; items=[a.split(':') for a in sys.argv[3:]]
d=pymupdf.open(pdf); P={}
for i,p in enumerate(d):
    w=[x for x in p.get_text('words') if x[1]>790 and x[0]>1050 and x[4].isdigit()]
    if w: P[w[0][4]]=i
W,H,Z=300,130,2.4; cols=2; rows=(len(items)+1)//2
im=Image.new('RGB',(int(W*Z*cols)+10,int((H*Z+16)*rows)),'white'); dr=ImageDraw.Draw(im)
for n,(no,x,y) in enumerate(items):
    x,y=float(x),float(y); r=pymupdf.Rect(x-W/2,y-H/2,x+W/2,y+H/2)
    t=Image.open(io.BytesIO(d[P[no]].get_pixmap(matrix=pymupdf.Matrix(Z,Z),clip=r).tobytes('png')))
    ox,oy=(n%2)*int(W*Z+10),(n//2)*int(H*Z+16); im.paste(t,(ox,oy+14)); dr.text((ox+2,oy+1),f'{no} @{x:.0f},{y:.0f}',fill='red')
im.save(out); print(im.size)
