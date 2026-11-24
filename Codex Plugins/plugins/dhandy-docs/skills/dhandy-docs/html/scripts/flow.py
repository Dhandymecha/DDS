# mermaid flowchart → 번호 붙은 단계 블록(HTML)과 단계 목록(Word) 공용 해석기.
# 외부 라이브러리 없이 돌아가고, 인쇄·모바일에서도 깨지지 않는다.
import re, html


def parse_mermaid(src):
    nodes, order, edges = {}, [], {}

    def node(tok):
        m = re.match(r'\s*([A-Za-z0-9_]+)\s*(.*)$', tok)
        if not m:
            return None
        nid, rest = m.group(1), m.group(2).strip()
        shape, text = "box", None
        if rest.startswith("{"):
            shape, text = "dec", rest.strip("{}").strip().strip('"')
        elif rest.startswith("(("):
            shape, text = "end", rest.strip("()").strip().strip('"')
        elif rest.startswith("(["):
            shape, text = "end", rest[2:-2].strip().strip('"')
        elif rest.startswith("("):
            shape, text = "end", rest.strip("()").strip().strip('"')
        elif rest.startswith("["):
            text = rest.strip("[]").strip().strip('"')
        if nid not in nodes:
            nodes[nid] = [shape, text or nid]
            order.append(nid)
        elif text:
            nodes[nid] = [shape, text]
        return nid

    for line in src.splitlines():
        line = line.strip()
        if not line or line.startswith(("flowchart", "graph", "%%", "classDef", "class ", "style ", "linkStyle", "subgraph", "end")):
            continue
        tokens = re.split(r'(--\s*"[^"]*"\s*-->|--\s*[^->"]+\s*-->|-->\|[^|]*\||-->|-\.->|==>)', line)
        prev, lab = None, None
        for t in tokens:
            t = t.strip()
            if not t:
                continue
            mm = re.match(r'--\s*"?([^"]*?)"?\s*-->$', t) or re.match(r'-->\|([^|]*)\|$', t)
            if mm:
                lab = mm.group(1).strip()
                continue
            if t in ("-->", "-.->", "==>"):
                continue
            ids = [node(s) for s in t.split("&")]
            ids = [x for x in ids if x]
            if prev:
                for p in prev:
                    for nid in ids:
                        edges.setdefault(p, []).append((nid, lab))
            prev, lab = ids, None
    return nodes, order, edges


def plain(t):
    """노드 글의 <br>를 Word용 ' / '로."""
    return re.sub(r"<br\s*/?>", " / ", t)


def _h(t):
    """HTML 이스케이프하되 노드 글 안의 <br>는 줄바꿈으로 살린다."""
    return re.sub(r"&lt;br\s*/?&gt;", "<br>", html.escape(t))


def render_flow(src, title):
    nodes, order, edges = parse_mermaid(src)
    num = {nid: i + 1 for i, nid in enumerate(order)}
    out = ['<div class="flow" role="list" aria-label="%s">' % html.escape(title)]
    for nid in order:
        shape, text = nodes[nid]
        outs = edges.get(nid, [])
        nxt = ""
        if shape == "dec" or len(outs) > 1 or (outs and outs[0][1]):
            items = ['<span class="br">%s<b>%d</b> %s</span>' % (_h(l) + " → " if l else "→ ", num[t], _h(plain(nodes[t][1]))) for t, l in outs]
            nxt = '<div class="flow-next">%s</div>' % "".join(items)
        elif outs and num[outs[0][0]] != num[nid] + 1:
            t = outs[0][0]
            nxt = '<div class="flow-next"><span class="br">→ <b>%d</b> %s</span></div>' % (num[t], _h(plain(nodes[t][1])))
        cls = {"dec": "flow-step dec", "end": "flow-step end"}.get(shape, "flow-step")
        out.append('<div class="%s" role="listitem"><span class="flow-no">%d</span><div><div class="flow-text">%s</div>%s</div></div>'
                   % (cls, num[nid], _h(text), nxt))
    out.append("</div>")
    return "\n".join(out)
