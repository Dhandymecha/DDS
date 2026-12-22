"""스킬 자체 점검: 링크 · 고아 파일 · 문법 · 공개 금지어 · 개인 경로.   python check_skill.py [금지어 파일]"""
import ast, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
R = Path(__file__).resolve().parents[1]; bad = []
files = [f for f in R.rglob('*') if f.is_file() and '__pycache__' not in f.parts and 'out' not in f.parts]
text = {f: f.read_text(encoding='utf-8') for f in files if f.suffix in ('.md', '.py', '.yaml', '.svg')}
deny = [r'[A-Z]:\\Users\\', r'/c/Users/', r'\\\\[A-Za-z]+[\\/]', r'\b192\.168\.', r'[\w.]+@[\w-]+\.\w+']
if len(sys.argv) > 1: deny += [l.strip() for l in Path(sys.argv[1]).read_text(encoding='utf-8').splitlines() if l.strip()]
linked = set()
for f, t in text.items():
    n = f.relative_to(R)
    if t.startswith('\ufeff'): bad.append(f'{n}: BOM')
    if re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', t): bad.append(f'{n}: 제어 문자')
    if f.suffix == '.py':
        try: ast.parse(t)
        except SyntaxError as e: bad.append(f'{n}: 문법 {e}')
    if f.suffix == '.md':
        if t.count('```') % 2: bad.append(f'{n}: 코드 블록이 안 닫힘')
        for u in re.findall(r'\]\(([^)#\s]+)', re.sub(r'```.*?```|`[^`]*`', '', t, flags=re.S)):
            if '://' in u: continue
            q = (f.parent / u).resolve(); linked.add(q)
            if not q.exists(): bad.append(f'{n}: 깨진 링크 {u}')
    if f.name != 'check_skill.py':
        for i, l in enumerate(t.split('\n'), 1):
            for d in deny:
                if re.search(d, l): bad.append(f'{n}:{i}: 금지 {d} | {l.strip()[:90]}')
bad += [f'{f.relative_to(R)}: 어디서도 링크하지 않음' for f in (R / 'chapters').glob('*.md') if f.resolve() not in linked]
alltext = '\n'.join(text.values())
bad += [f'{f.relative_to(R)}: 안내에 없는 도구' for f in (R / 'tools').glob('*.py') if f.name not in text[R / 'chapters/11-build-tools.md']]
bad += [f'없는 도구 이름 {x}' for x in sorted(set(re.findall(r'`(?:tools/)?(\w+\.py)', alltext))) if x != 'build.py' and not any(f.name == x for f in files)]
print('파일', len(files), '· 글 파일', len(text), '· 링크', len(linked), '· 문제', len(bad)); print('\n'.join(bad)); sys.exit(bool(bad))
