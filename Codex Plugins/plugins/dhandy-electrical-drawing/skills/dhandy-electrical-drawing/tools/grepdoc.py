import pymupdf,sys,re
sys.stdout.reconfigure(encoding='utf-8')
d=pymupdf.open(sys.argv[1]); pats=sys.argv[2:]
for p in d:
    w=[x for x in p.get_text('words') if x[1]>790 and x[0]>1050 and x[4].isdigit()]
    no=w[0][4] if w else '?'
    t=p.get_text()
    for pat in pats:
        for m in re.finditer(pat,t):
            a=max(0,m.start()-40); print(no,pat,'|',t[a:m.end()+70].replace('\n',' / '))
