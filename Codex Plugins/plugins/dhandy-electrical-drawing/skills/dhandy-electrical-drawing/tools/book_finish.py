"""책의 마무리: 짝 맺기 → 설명 블록 링크 점검 → (전위명 링크) → HTML → 미연결_참조.json · 글_점검.json.

    import sys; sys.path[:0] = ['<스킬>/engine', '<스킬>/tools']
    from book_finish import finish
    sys.exit(finish(book, 'out/x.html'))      # 짝 없는 행선이 있으면 1
"""
import collections, json, sys
from pathlib import Path


def finish(book, out_html, netlinks=False):
    import iec_lib   # 호출 쪽이 engine을 sys.path에 넣은 뒤라야 한다
    out = Path(out_html); out.parent.mkdir(parents=True, exist_ok=True)
    save = lambda n, v: (out.parent / n).write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding='utf-8')
    unres = book.resolve()   # 짝 없는 행선 목록. DEV: key는 짝이 없어도 여기 안 나오므로 끝 수를 센다
    ends = collections.Counter(x['key'] for x in book.xrefs)
    for k in sorted(k for k, v in ends.items() if k.startswith('DEV:') and v < 2):
        unres.append({'쪽': '?', '키': k, '사유': '설명 블록 링크 짝 없음(DEV)'})
    for p in book.pages:   # 선번도 쪽 연결도 닿지 않은 선(nolabel_geo가 안 보는 AC 선까지 본다)
        for kind, ends_ in p.unlabeled_wires(): unres.append({'쪽': str(p.no), '키': '번호 없는 선', '사유': f'{kind} {ends_}'})
    if netlinks:
        import netlink
        save('링크_점검.json', netlink.check(book, apply=True))
    iec_lib.write_html(book, out, '')
    notes = [{'쪽': str(a), '까닭': b, '글': c} for a, b, c in dict.fromkeys(iec_lib.NOTES)]
    save('미연결_참조.json', unres); save('글_점검.json', notes)
    print('쪽', len(book.pages), '· key 끝 수', dict(collections.Counter(ends.values())), '· 짝 없는 행선 · 번호 없는 선', len(unres), '· 글 점검', len(notes))
    for u in unres: print('  ', u)
    many = [k for k, v in ends.items() if v > 2]
    if many: print('  key 하나에 끝이 셋 이상(의도한 것인지 확인):', ', '.join(many[:12]))
    return 1 if unres else 0


if __name__ == '__main__':
    sys.exit(__doc__)
