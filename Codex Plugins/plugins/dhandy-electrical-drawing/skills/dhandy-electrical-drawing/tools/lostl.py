"""줄 단위: 옛 줄이 괄호를 갖고, 새 판 같은 쪽에 같은 머리로 시작하되 괄호가 짧아지거나 없는 줄. python lostl.py old new"""
import pymupdf,sys,re,collections,json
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
        m[no]=L
    return m
A,B=pg(sys.argv[1]),pg(sys.argv[2]); R=[]
for k,L in A.items():
    cb=collections.Counter(B.get(k,[])); ca=collections.Counter(L)
    gone=list((ca-cb).elements()); new=list((cb-ca).elements())
    for t in gone:
        if '(' not in t: continue
        h=t.split('(')[0].strip().rstrip(':·')
        if len(h)<2: continue
        c=[n for n in new if n.startswith(h) or n.replace(' ','').startswith(h.replace(' ',''))]
        if c:
            best=max(c,key=len)
            if len(best)<len(t): R.append((k,t,best))
        else: R.append((k,t,None))
json.dump(R,open('imgqa/lostl.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
print(len(R))
seen=collections.Counter()
for k,t,b in R:
    key=re.sub(r'\d+','#',t)[:40]
    seen[key]+=1
    if seen[key]<=2: print(k,'|',t[:85],'=>',(b or '-')[:70])
print(seen.most_common(12))
