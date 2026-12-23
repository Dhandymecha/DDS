# 한국어 원고 문체 검사. 금지 항목은 0건이어야 하고(있으면 종료 코드 1), 주의 항목은 건수와 문장을 보여 준다.
# 사용: python -I check_writing.py <원고.md|.html|.txt> [--internal] [--names 이름1,이름2] [--allow 정규식] [--quiet]
#   --internal  사내 문서: 내부 ID·AI 언급 검사를 끈다
#   --names     고객 문서에 나오면 안 되는 사람 이름
#   --allow     이 정규식에 맞는 찾음은 건너뛴다
#   --quiet     줄 목록 없이 건수 표만
import sys, re, html, pathlib

sys.stdout.reconfigure(encoding="utf-8")
if len(sys.argv) < 2:
    print(__doc__ or "사용: python -I check_writing.py <원고> [--internal] [--names a,b] [--allow 정규식] [--quiet]")
    sys.exit(2)

path = pathlib.Path(sys.argv[1])
args = sys.argv[2:]
internal = "--internal" in args
quiet = "--quiet" in args
names, allow = [], None
for i, a in enumerate(args):
    if a == "--names" and i + 1 < len(args):
        names = [n for n in args[i + 1].split(",") if n]
    if a == "--allow" and i + 1 < len(args):
        allow = re.compile(args[i + 1])

text = path.read_text(encoding="utf-8")
if path.suffix.lower() in (".html", ".htm"):
    text = re.sub(r"<(script|style|pre|code)[^>]*>.*?</\1>", "", text, flags=re.S | re.I)
    text = re.sub(r"data:[^\"')]+", "", text)
    text = re.sub(r"<br\s*/?>|</(p|li|tr|h\d|div)>", "\n", text, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
else:
    text = re.sub(r"^```.*?^```", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S | re.M)
    text = re.sub(r"`[^`\n]*`", "", text)
    text = re.sub(r"(!?\[[^\]]*\])\([^)]*\)", r"\1", text)
    text = re.sub(r"^---\n.*?\n---\n", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)

HARD = [
    ("대시", r"[—–]"),
    ("금지 낱말", r"원천|핵심은|핵심:|주목할 점|중요한 것은|결론적으로|요약하면|정리하자면"),
]
if not internal:
    HARD += [
        ("내부 ID", r"\b(AP|OI|DEC|E0|D|K|N|RQ|CR)-\d{1,4}\b"),
        ("커밋·브랜치", r"origin/|\b[0-9a-f]{7,10}\b(?=.*(커밋|commit|push))"),
        ("AI 언급", r"\b(AI|Claude|Codex|GPT|ChatGPT|LLM)\b|인공지능|생성형|에이전트|세션"),
    ]
if names:
    HARD.append(("사람 이름", "|".join(map(re.escape, names))))

SOFT = [
    ("A가 아니라 B", r"(이|가)?\s?아니라"),
    ("하이픈 대시", r"\S - \S"),
    ("문장 중간 콜론", r"[가-힣]\s?:\s[가-힣]"),
    ("굵은 머리말 콜론", r"\*\*[^*]{1,20}\*\*\s?:"),
    ("번역투", r"에 대해서?|를 통해|을 통해|에 있어서?|로 인해|으로 인해|되어지|되어진|를 가지(다|고|는)|을 가지(다|고|는)"),
    ("할 수 있다", r"할 수 있(다|습니다|는)"),
    ("상투 마무리", r"이를 통해|라고 할 수 있|라고 볼 수 있|도움이 되(었으면|길)|기대된다"),
    ("과장 형용사", r"획기적|혁신적|다양한|효과적으로|매우|굉장히|대폭"),
    ("화살표 줄임", r"[가-힣a-zA-Z0-9)]\s?(→|->)\s?[가-힣]"),
]

def scan(rules):
    found = {name: [] for name, _ in rules}
    for no, line in enumerate(text.splitlines(), 1):
        if re.fullmatch(r"\s*\|?[\s:|-]*\|?\s*", line):
            continue
        line = re.sub(r"^\s*(표|그림):\s?", "", line)   # dhandy-docs 표·그림 제목 꼴은 콜론 검사에서 뺀다
        for name, pat in rules:
            for m in re.finditer(pat, line):
                if allow and allow.search(m.group(0)):
                    continue
                found[name].append((no, m.group(0), line.strip()[:100]))
    return found

hard, soft = scan(HARD), scan(SOFT)
nh = sum(len(v) for v in hard.values())
ns = sum(len(v) for v in soft.values())

print(f"문체 검사 {path.name}  금지 {nh}건 · 주의 {ns}건")
print("구분\t항목\t건수")
for kind, found in (("금지", hard), ("주의", soft)):
    for name, hits in found.items():
        print(f"{kind}\t{name}\t{len(hits)}")
if not quiet:
    for kind, found in (("금지", hard), ("주의", soft)):
        for name, hits in found.items():
            for no, word, line in hits:
                print(f"{kind}\t{name}\t{no}행\t{word}\t{line}")
sys.exit(1 if nh else 0)
