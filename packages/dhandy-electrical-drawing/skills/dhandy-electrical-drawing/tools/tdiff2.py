"""쪽 제목으로 짝지어 글이 달라진 쪽 · 새 쪽. 쪽 주소 숫자(&MUL/121.4 · 121.4 · 3~4자리 쪽 번호)는 뺀다. python tdiff2.py <옛 pdf> <새 pdf> <out.json>"""
import pymupdf,sys,re,collections,json
sys.stdout.reconfigure(encoding='utf-8')
NUM=re.compile(r'^(&[A-Z]+/)?[\d.]*\d(\.[\d])?$|^/?\d{1,4}(\.\d+)?$')
def pages(fn):
    d=pymupdf.open(fn); out=[]
    for p in d:
        ws=p.get_text('words')
        w=[x for x in ws if x[1]>790 and x[0]>1050 and x[4].isdigit()]
        no=w[0][4] if w else f'x{p.number}'
        title=' '.join(x[4] for x in sorted([x for x in ws if x[1]>800 and 170<x[0]<520],key=lambda x:(round(x[1]),x[0])))
        txt=collections.Counter(re.sub(r'\d+','#',x[4]) if False else x[4] for x in ws if x[1]<=790 and not NUM.match(x[4]))
        out.append((no,title,txt))
    return out
A,B=pages(sys.argv[1]),pages(sys.argv[2])
seen=collections.Counter(); amap=collections.defaultdict(list)
for no,t,c in A: amap[t].append((no,c))
res={'new':[],'changed':[],'same':0}; used=collections.Counter()
for no,t,c in B:
    k=used[t]; used[t]+=1
    if t in amap and k<len(amap[t]):
        oc=amap[t][k][1]
        if oc==c: res['same']+=1
        else:
            d=(oc-c)|(c-oc); res['changed'].append([no,t[:50],len(d)])
    else: res['new'].append([no,t[:60]])
json.dump(res,open(sys.argv[3],'w',encoding='utf-8'),ensure_ascii=False)
print('같음',res['same'],'달라짐',len(res['changed']),'새',len(res['new']))
print('새',[x[0] for x in res['new']]); print('달라짐',[(x[0],x[2]) for x in res['changed']])
