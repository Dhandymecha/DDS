# HTML → A4 PDF(Edge 헤드리스). 표지는 CSS @page cover(margin 0)로 풀 블리드, 본문 쪽만 18/13 mm 여백.
# 사용: python -I print_pdf.py <문서.html> [결과.pdf]
import sys, os, subprocess, tempfile, shutil, pathlib

sys.stdout.reconfigure(encoding="utf-8")
html = pathlib.Path(sys.argv[1]).resolve()
pdf = pathlib.Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else html.with_suffix(".pdf")
cands = [os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
         os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe")]
edge = next((c for c in cands if os.path.exists(c)), None)
if not edge:
    sys.exit("msedge.exe를 찾지 못했다")
tmp = tempfile.mkdtemp(prefix="edge_pdf_")
pdf.unlink(missing_ok=True)
subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp}",
                "--no-pdf-header-footer", "--virtual-time-budget=8000", f"--print-to-pdf={pdf}", html.as_uri()],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
shutil.rmtree(tmp, ignore_errors=True)
if not pdf.exists():
    sys.exit(f"PDF가 만들어지지 않았다: {pdf}")
print("pdf:", pdf)
r = subprocess.run([sys.executable, "-I", str(pathlib.Path(__file__).resolve().parents[2] / "qa" / "check_cover.py"), str(pdf)])
sys.exit(r.returncode)
