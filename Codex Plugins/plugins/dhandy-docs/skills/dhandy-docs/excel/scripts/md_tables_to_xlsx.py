# md 안의 표를 단디메카 서식 xlsx로 옮긴다(표 하나 = 시트 하나). 대응표·확인 목록·BOM 정리본 같은 '같이 고치는 표'용.
# 견적서·WBS는 이 도구가 아니라 excel/quote·excel/wbs 기준본을 복사해 쓴다.
# 사용: python -I md_tables_to_xlsx.py <본문.md> <doc.json> <결과.xlsx>
import sys, re, json, pathlib
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

sys.stdout.reconfigure(encoding="utf-8")
md = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
meta = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
out = pathlib.Path(sys.argv[3])

FONT = "Pretendard"
thin = Side(style="thin", color="C9C9C9")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HEAD = PatternFill("solid", fgColor="F2F2F2")
STATUS = [(("확정", "충족", "적합", "수용", "완료", "있음"), "E2F0D9"),
          (("조건부", "잠정", "시험 중", "남은 위험"), "FFF2CC"),
          (("미결", "협의", "시운전 확인", "시험 후 확정", "자료", "계산 전", "설계 검토 중", "없음"), "FFF2EC")]
def is_id_header(text):
    c = " ".join(text.strip().lower().replace("_", " ").split()).replace(" ", "").replace("**", "")
    return c == "id" or c.endswith("id") or "번호" in c or "코드" in c or c in {"partno", "partno.", "rev", "rev.", "no", "no."}
def clean(t): return re.sub(r"\*\*|`", "", t).replace("<br>", "\n")

tables, title, i = [], None, 0
while i < len(md):
    ln = md[i]
    if ln.startswith("표: "):
        title = re.sub(r"\s*\{[^}]*\}", "", ln[3:]).strip(); i += 1; continue
    if ln.startswith("## ") or ln.startswith("# "):
        title = title or re.sub(r"^#+\s*", "", ln)
    if ln.lstrip().startswith("|"):
        rows = []
        while i < len(md) and md[i].lstrip().startswith("|"):
            r = [c.strip() for c in md[i].strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in r): rows.append(r)
            i += 1
        tables.append((title or f"표 {len(tables) + 1}", rows)); title = None; continue
    i += 1
if not tables:
    sys.exit("표가 없다")

wb = Workbook(); wb.remove(wb.active)
used = set()
for n, (title, rows) in enumerate(tables, 1):
    name = re.sub(r"[\[\]\*\?/\\:]", " ", f"{n}. {title}")[:31].strip()
    while name in used: name = name[:28] + f"~{n}"
    used.add(name)
    ws = wb.create_sheet(name)
    ws.append([clean(title)]); ws["A1"].font = Font(name=FONT, size=10, bold=True, color="6F6F6F")
    head = rows[0]
    ws.append([clean(h) for h in head])
    for r in rows[1:]:
        ws.append([clean(c) for c in r])
    ncol = len(head)
    for c in range(1, ncol + 1):
        col = [str(ws.cell(row=rr, column=c).value or "") for rr in range(2, ws.max_row + 1)]
        idcol = is_id_header(head[c - 1])
        longest = max((max((len(x) for x in v.split("\n")), default=0) for v in col), default=4)
        ws.column_dimensions[get_column_letter(c)].width = min(max(longest * (1.0 if idcol else 1.6) + 2, 8), 60)
        for rr in range(2, ws.max_row + 1):
            cell = ws.cell(row=rr, column=c)
            cell.border = BORDER
            cell.font = Font(name=FONT, size=9, bold=(rr == 2))
            cell.alignment = Alignment(vertical="center", wrap_text=not idcol, horizontal="center" if (idcol or rr == 2) else "left")
            if rr == 2:
                cell.fill = HEAD
            else:
                v = str(cell.value or "")
                for keys, color in STATUS:
                    if any(v.startswith(k) for k in keys) and len(v) <= 12:
                        cell.fill = PatternFill("solid", fgColor=color); break
    ws.freeze_panes = "A3"
    ws.auto_filter.ref = f"A2:{get_column_letter(ncol)}{ws.max_row}"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "landscape" if ncol >= 6 else "portrait"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "2:2"
    ws.oddHeader.left.text = meta.get("header_title", meta.get("title", ""))
    ws.oddHeader.right.text = "DHANDY MECHA"
    ws.oddFooter.left.text = f'{meta.get("docno", "")} | {meta.get("version", "")}'
    ws.oddFooter.right.text = "&P / &N"
wb.properties.creator = "단디메카"
wb.properties.title = meta.get("title", "")
wb.save(out)
print("ok", out, "시트", len(tables))
