# 고객 문서 글자 검사: 내부 ID·AI 언급·사람 이름 표·금지 낱말·대시를 찾는다. 찾으면 줄 번호와 함께 보이고 1로 끝난다.
# 사용: python -I check_text.py <파일.md|.html> [--names 이름1,이름2] [--allow 패턴]
import sys, re, pathlib, html
sys.stdout.reconfigure(encoding="utf-8")

path = pathlib.Path(sys.argv[1])
args = sys.argv[2:]
names = []
allow = None
for i, a in enumerate(args):
    if a == "--names": names = [n for n in args[i + 1].split(",") if n]
    if a == "--allow": allow = re.compile(args[i + 1])
text = path.read_text(encoding="utf-8")
text = re.sub(r"(!?\[[^\]]*\])\([^)]*\)", r"\1", text)   # 그림·링크 경로는 문서에 보이지 않으므로 검사에서 뺀다
if path.suffix.lower() in (".html", ".htm"):
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", text, flags=re.S)
    text = re.sub(r"data:[^\"')]+", "", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))

RULES = [
    ("내부 ID", r"\b(AP|OI|DEC|E0|D|K|N|FAT|RQ|CR)-\d{1,4}\b"),
    ("커밋·브랜치", r"\b[0-9a-f]{7,10}\b(?=.*(커밋|commit|push))|origin/|\bsw/|\bplc/"),
    ("AI 언급", r"\b(AI|Claude|Codex|GPT|ChatGPT|LLM|에이전트|세션)\b|인공지능|생성형"),
    ("금지 낱말", r"원천|핵심은|주목할 점|결론적으로|요약하면"),
    ("대시", r" [—–] |—"),
]
hits = 0
for no, line in enumerate(text.splitlines(), 1):
    for name, pat in RULES + [("사람 이름", "|".join(map(re.escape, names)))] * bool(names):
        for m in re.finditer(pat, line):
            if allow and allow.search(m.group(0)): continue
            hits += 1
            print(f"{name}\t{no}\t{m.group(0)}\t{line.strip()[:90]}")
print(f"글자 검사 {path.name}: {hits}건")
sys.exit(1 if hits else 0)
