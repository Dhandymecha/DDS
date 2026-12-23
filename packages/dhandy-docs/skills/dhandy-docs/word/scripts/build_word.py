# md + doc.json → docx → (Word로 PDF·쪽 번호) → 목차 쪽 번호 채워 다시 docx → 최종 PDF → 구조 QA → 표지 풀 블리드 검사 → 글자 검사
# 사용: python -I build_word.py <본문.md> <doc.json> <결과.docx> [--no-pdf]
# Word 데스크톱이 있어야 PDF가 나온다(render.ps1, 읽기 전용으로 열고 docx는 다시 저장하지 않는다).
import sys, subprocess, pathlib

sys.stdout.reconfigure(encoding="utf-8")
here = pathlib.Path(__file__).resolve().parent
root = here.parents[1]
md, meta, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]).resolve()
no_pdf = "--no-pdf" in sys.argv
pdf, pages = out.with_suffix(".pdf"), out.with_suffix(".pages.tsv")
py = [sys.executable, "-I"]

def run(cmd, check=True):
    r = subprocess.run([str(c) for c in cmd])
    if check and r.returncode:
        sys.exit(f"실패: {cmd[2] if len(cmd) > 2 else cmd}")
    return r.returncode

def render():
    run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", here / "render.ps1", "-In", out, "-OutPdf", pdf, "-OutPages", pages])

run(py + [here / "gen.py", md, meta, out])
if not no_pdf:
    render()
    run(py + [here / "gen.py", md, meta, out, pages])    # 목차 쪽 번호
    render()
    pages.unlink(missing_ok=True)
fails = run(py + [here / "qa_word_template.py", out], check=False)
if not no_pdf:
    fails |= run(py + [root / "qa" / "check_cover.py", pdf], check=False)
fails |= run(py + [root / "qa" / "check_text.py", md], check=False)
print("완료" if not fails else "검사 실패 항목이 있다. 고친 뒤 배포", out)
sys.exit(1 if fails else 0)
