"""두 PDF의 쪽별 글 차이(왼쪽 위 도곽 안). python tdiff.py old new out"""
import pymupdf,sys,collections,json
sys.stdout.reconfigure(encoding='utf-8')
def pg(fn):
    d=pymupdf.open(fn); m={}
    for i,p in enumerate(d):
        w=[x for x in p.get_text('words') if x[1]>790 and x[0]>1050 and x[4].isdigit()]
        no=w[0][4] if w else f'x{i}'
        L=[]
        for b in p.get_text('dict')['blocks']:
            for l in b.get('lines',[]):
                t=''.join(s['text'] for s in l['spans']).strip()
                if t: L.append(t)
        m[no]=collections.Counter(L)
    return m
A,B=pg(sys.argv[1]),pg(sys.argv[2]); out={}
for k in B:
    a=A.get(k,collections.Counter()); b=B[k]
    rem=list((a-b).elements()); add=list((b-a).elements())
    if rem or add: out[k]={'old':rem,'new':add}
json.dump(out,open(sys.argv[3],'w',encoding='utf-8'),ensure_ascii=False,indent=0)
print(len(out),' '.join(out)); print('only-old',[k for k in A if k not in B],'only-new',[k for k in B if k not in A])
