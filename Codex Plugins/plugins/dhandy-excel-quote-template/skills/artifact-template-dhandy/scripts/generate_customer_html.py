"""Generate a self-contained customer quotation HTML from an approved draft."""

from __future__ import annotations

import argparse
import base64
import html
import json
import re
from pathlib import Path
from typing import Any

from generate_review import approval_state, calculate, content_hash, money


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
ASSET_DIR = SKILL_DIR / "assets"
SUPPLIER = {
    "company": "(주)단디메카",
    "representative": "이건희",
    "business_no": "503-87-01208",
    "address": "경기도 의왕시 오전공업길 19, 대현테크노월드 206호",
    "contact": "국형주 이사 · 010-6662-9591 · hj.kook@dhandy.co.kr",
    "website": "www.dhandy.co.kr",
}


def asset_uri(path: Path, mime_type: str) -> str:
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def text(value: Any) -> str:
    return html.escape(str(value or ""))


def quantity(value: Any) -> str:
    number = float(value)
    return str(int(number)) if number.is_integer() else f"{number:g}"


def safe_filename(value: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*]+', "-", value).strip(" .")
    return cleaned or "quotation"


def cost_class(value: str) -> str:
    return {
        "재료비": "material",
        "인건비": "labor",
        "경비": "expense",
    }.get(value, "mixed")


def item_rows(data: dict[str, Any], result: dict[str, Any]) -> list[list[dict[str, Any]]]:
    items_by_category: dict[str, list[dict[str, Any]]] = {}
    for item in result["items"]:
        items_by_category.setdefault(item["category_code"], []).append(item)

    groups: list[list[dict[str, Any]]] = []
    for category in result["categories"]:
        group = [
            {
                "kind": "category",
                "code": category["code"],
                "cost_type": category["cost_type"],
                "name": category["name"],
                "basis": category["basis"],
                "unit": "",
                "quantity": "",
                "unit_price": "",
                "amount": category["amount"],
            }
        ]
        category_items = items_by_category.get(category["code"], [])
        rendered: set[str] = set()
        for subcategory in category.get("subcategories", []):
            group.append(
                {
                    "kind": "subcategory",
                    "code": subcategory["code"],
                    "cost_type": subcategory["cost_type"],
                    "name": subcategory["name"],
                    "basis": subcategory["basis"],
                    "unit": "",
                    "quantity": "",
                    "unit_price": "",
                    "amount": subcategory["amount"],
                }
            )
            for item in category_items:
                if item["subcategory_code"] != subcategory["code"]:
                    continue
                rendered.add(item["code"])
                group.append(_item_row(item))
        for item in category_items:
            if item["code"] not in rendered:
                group.append(_item_row(item))
        groups.append(group)
    totals = result["totals"]
    groups.append(
        [
            {
                "kind": "category",
                "code": "70.00",
                "cost_type": "경비·이윤",
                "name": "일반관리비 및 기업이윤",
                "basis": "실험 기자재 비용 제외 후 산정",
                "unit": "",
                "quantity": "",
                "unit_price": "",
                "amount": totals["management"] + totals["profit"],
            },
            {
                "kind": "item",
                "code": "70.01",
                "cost_type": "경비",
                "name": "일반관리비 및 간접 제조비",
                "basis": "설비·제작·개발비 기준 7% / 실험 기자재 비용 제외",
                "unit": "%",
                "quantity": "7%",
                "unit_price": "",
                "amount": totals["management"],
            },
            {
                "kind": "item",
                "code": "70.02",
                "cost_type": "이윤",
                "name": "기업이윤",
                "basis": "설비·제작·개발비와 관리비 기준 10% / 실험 기자재 비용 제외",
                "unit": "%",
                "quantity": "10%",
                "unit_price": "",
                "amount": totals["profit"],
            },
        ]
    )
    return groups


def _item_row(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "kind": "item",
        "code": item["code"],
        "cost_type": item["cost_type"],
        "name": item["name"],
        "basis": item["basis"],
        "unit": item["unit"],
        "quantity": quantity(item["quantity"]),
        "unit_price": item["unit_price"],
        "amount": item["amount"],
    }


def split_large_group(group: list[dict[str, Any]], capacity: int) -> list[list[dict[str, Any]]]:
    if len(group) <= capacity:
        return [group]
    header = group[0]
    body = group[1:]
    chunks: list[list[dict[str, Any]]] = []
    first_size = capacity - 1
    chunks.append([header, *body[:first_size]])
    body = body[first_size:]
    while body:
        continuation = dict(header)
        continuation["kind"] = "subcategory"
        continuation["name"] = f"{header['name']} (계속)"
        continuation["amount"] = ""
        take = capacity - 1
        chunks.append([continuation, *body[:take]])
        body = body[take:]
    return chunks


def paginate(groups: list[list[dict[str, Any]]]) -> list[list[dict[str, Any]]]:
    regular_capacity = 37
    final_capacity = 28
    expanded: list[list[dict[str, Any]]] = []
    for group in groups:
        expanded.extend(split_large_group(group, regular_capacity))

    final_groups: list[list[dict[str, Any]]] = []
    final_count = 0
    while expanded and final_count + len(expanded[-1]) <= final_capacity:
        group = expanded.pop()
        final_groups.insert(0, group)
        final_count += len(group)

    if not final_groups and expanded:
        last = expanded.pop()
        split_at = max(1, len(last) - final_capacity + 1)
        expanded.append(last[:split_at])
        continuation = dict(last[0])
        continuation["kind"] = "subcategory"
        continuation["name"] = f"{last[0]['name']} (계속)"
        continuation["amount"] = ""
        final_groups = [[continuation, *last[split_at:]]]

    pages: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for group in expanded:
        if current and len(current) + len(group) > regular_capacity:
            pages.append(current)
            current = []
        current.extend(group)
    if current:
        pages.append(current)
    pages.append([row for group in final_groups for row in group])
    return [page for page in pages if page]


def render_rows(rows: list[dict[str, Any]]) -> str:
    rendered = []
    for row in rows:
        amount = money(row["amount"]) if row["amount"] != "" else ""
        unit_price = money(row["unit_price"]) if row["unit_price"] != "" else ""
        rendered.append(
            f'<tr class="{row["kind"]}" data-code="{text(row["code"])}" data-amount="{text(row["amount"])}">'
            f'<td class="code">{text(row["code"])}</td>'
            f'<td class="cost-cell"><span class="cost {cost_class(row["cost_type"])}">{text(row["cost_type"])}</span></td>'
            f'<td class="name">{text(row["name"])}</td>'
            f'<td class="basis">{text(row["basis"])}</td>'
            f'<td class="unit">{text(row["unit"])}</td>'
            f'<td class="qty">{text(row["quantity"])}</td>'
            f'<td class="number">{unit_price}</td>'
            f'<td class="number amount">{amount}</td>'
            "</tr>"
        )
    return "".join(rendered)


def detail_page(
    data: dict[str, Any],
    result: dict[str, Any],
    rows: list[dict[str, Any]],
    page_index: int,
    page_count: int,
    final_page: bool,
) -> str:
    totals = result["totals"]
    summary = ""
    assumptions = ""
    if final_page:
        assumptions = "".join(f"<li>{text(value)}</li>" for value in data.get("assumptions", []))
        summary = f"""
        <div class="final-grid">
          <section class="cost-summary">
            <h3>원가 구성</h3>
            <dl><dt>재료비</dt><dd>{money(totals['cost_breakdown']['재료비'])}</dd>
                <dt>인건비</dt><dd>{money(totals['cost_breakdown']['인건비'])}</dd>
                <dt>경비</dt><dd>{money(totals['cost_breakdown']['경비'])}</dd>
                <dt>기업이윤</dt><dd>{money(totals['profit'])}</dd></dl>
          </section>
          <section class="total-summary">
            <div><span>산출 금액</span><b>{money(totals['calculated'])}</b></div>
            <div><span>견적 단위 조정</span><b>{money(totals['adjustment'])}</b></div>
            <div><span>협의 할인</span><b>{money(totals['negotiation'])}</b></div>
            <div class="final"><span>최종 공급가 (VAT 별도)</span><b>₩ {money(totals['final_supply'])}</b></div>
            <div><span>VAT 포함 금액</span><b>₩ {money(totals['vat_included'])}</b></div>
          </section>
        </div>
        {f'<ul class="notes">{assumptions}</ul>' if assumptions else ''}
        """
    return f"""
    <section class="page detail-page">
      <div class="top-band"></div>
      <div class="detail-inner">
        <header class="detail-header"><div><small>COST BREAKDOWN</small><h2>상세 견적 내역</h2></div>
          <div class="detail-meta"><b>{text(data['quote']['quote_no'])}</b><span>{text(data['project']['title'])}</span></div></header>
        <div class="basis-line"><span>비용 구분별 자재비 · M/D 노무비 · 수행 경비</span><b>KRW / VAT EXCLUDED</b></div>
        <table class="detail-table"><colgroup><col class="c-code"><col class="c-type"><col class="c-name"><col class="c-basis"><col class="c-unit"><col class="c-qty"><col class="c-price"><col class="c-amount"></colgroup>
          <thead><tr><th>CODE</th><th>비용 구분</th><th>품명</th><th>규격 및 산출 근거</th><th>단위</th><th>수량</th><th>단가</th><th>금액</th></tr></thead>
          <tbody>{render_rows(rows)}</tbody></table>
        {summary}
      </div>
      <footer><span>Dhandy Mecha Co., Ltd. &nbsp;|&nbsp; {SUPPLIER['website']}</span><span>{page_index + 1} / {page_count + 1} &nbsp; CONFIDENTIAL QUOTATION</span></footer>
    </section>
    """


def cover_page(data: dict[str, Any], result: dict[str, Any], logo: str, stamp: str, page_count: int) -> str:
    totals = result["totals"]
    category_rows = "".join(
        f"<tr data-cover-amount=\"{category['amount']}\"><td>{text(category['code'])}</td><td>{text(category['name'])}</td><td>{text(category['basis'])}</td><td>{money(category['amount'])}</td></tr>"
        for category in result["categories"]
    )
    charge_rows = (
        f'<tr data-cover-amount="{totals["management"]}"><td>70.01</td><td>일반관리비 및 간접 제조비</td><td>실험 기자재 제외 기준 7%</td><td>{money(totals["management"])}</td></tr>'
        f'<tr data-cover-amount="{totals["profit"]}"><td>70.02</td><td>기업이윤</td><td>실험 기자재 제외 기준 10%</td><td>{money(totals["profit"])}</td></tr>'
    )
    commercial = data.get("commercial", {})
    return f"""
    <section class="page cover-page">
      <div class="top-band"></div>
      <div class="cover-inner">
        <header class="cover-header"><img class="logo" src="{logo}"><div class="quote-id"><b>OFFICIAL QUOTE</b><span>{text(data['quote']['quote_no'])}</span><span>{text(data['quote']['quote_date']).replace('-', '. ')}</span></div></header>
        <div class="title-block"><h1>QUOTATION</h1><b>AUTOMATION SYSTEM DEVELOPMENT / COST PROPOSAL</b><div class="rule"></div><h2>{text(data['project']['title'])}</h2></div>
        <div class="party-grid">
          <section><small>CLIENT</small><b>{text(data['client']['company'])}</b></section>
          <section><small>TO</small><b>{text(data['client']['recipient'])}</b></section>
          <section><small>PROJECT SCOPE</small><p>{text(data['project']['scope'])}</p></section>
          <section class="supplier"><small>SUPPLIER INFORMATION</small><img class="stamp" src="{stamp}" alt="단디메카 직인"><p><em>회사</em> {SUPPLIER['company']} · 대표 {SUPPLIER['representative']} · 사업자 {SUPPLIER['business_no']}<br><em>본사</em> {SUPPLIER['address']}<br><em>견적 담당</em> {SUPPLIER['contact']}</p></section>
        </div>
        <div class="cover-table-title"><b>견적 금액 구성</b><span>KRW / VAT EXCLUDED</span></div>
        <table class="cover-table"><thead><tr><th>CODE</th><th>항목</th><th>구성 기준</th><th>금액</th></tr></thead><tbody>{category_rows}{charge_rows}
          <tr class="adjust" data-cover-amount="{totals['adjustment']}"><td>ADJ.</td><td>견적 단위 조정</td><td>1,000원 단위 끝단 조정</td><td>{money(totals['adjustment'])}</td></tr>
          <tr class="adjust" data-cover-amount="{totals['negotiation']}"><td>NEG.</td><td>협의 할인</td><td>협의 조건 반영</td><td>{money(totals['negotiation'])}</td></tr></tbody></table>
        <div class="grand-total" data-final-supply="{totals['final_supply']}"><span>최종 견적 금액</span><b>₩ {money(totals['final_supply'])}</b></div>
        <div class="vat-line"><span>VAT 포함 금액</span><b>₩ {money(totals['vat_included'])}</b></div>
        <div class="commercial-grid"><div><small>결제 조건</small><b>{text(commercial.get('payment_terms', '별도 협의'))}</b></div><div><small>납기</small><b>{text(commercial.get('delivery', '별도 협의'))}</b></div><div><small>설치 장소</small><b>{text(commercial.get('installation', '별도 협의'))}</b></div><div><small>견적 유효기간</small><b>견적일로부터 {int(data['quote'].get('valid_days', 60))}일</b></div></div>
      </div>
      <footer><span>Dhandy Mecha Co., Ltd. &nbsp;|&nbsp; {SUPPLIER['website']}</span><span>1 / {page_count + 1} &nbsp; CONFIDENTIAL QUOTATION</span></footer>
    </section>
    """


def render_html(data: dict[str, Any], result: dict[str, Any]) -> str:
    logo = asset_uri(ASSET_DIR / "dhandy-logo.png", "image/png")
    stamp = asset_uri(ASSET_DIR / "company-stamp.png", "image/png")
    regular_font = asset_uri(ASSET_DIR / "fonts" / "Pretendard-Regular.woff2", "font/woff2")
    semibold_font = asset_uri(ASSET_DIR / "fonts" / "Pretendard-SemiBold.woff2", "font/woff2")
    bold_font = asset_uri(ASSET_DIR / "fonts" / "Pretendard-Bold.woff2", "font/woff2")
    pages = paginate(item_rows(data, result))
    detail_pages = "".join(
        detail_page(data, result, rows, index, len(pages), index == len(pages))
        for index, rows in enumerate(pages, 1)
    )
    cover = cover_page(data, result, logo, stamp, len(pages))
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{text(data['project']['title'])} - {text(data['quote']['quote_no'])}</title>
<style>
@font-face{{font-family:Pretendard;src:url('{regular_font}') format('woff2');font-weight:400}}@font-face{{font-family:Pretendard;src:url('{semibold_font}') format('woff2');font-weight:600}}@font-face{{font-family:Pretendard;src:url('{bold_font}') format('woff2');font-weight:700}}
@page{{size:A4 portrait;margin:0}}*{{box-sizing:border-box}}html,body{{margin:0;padding:0;background:#d9d9d9;color:#292929;font-family:Pretendard,Arial,sans-serif;letter-spacing:0}}.page{{position:relative;width:210mm;height:297mm;margin:8mm auto;background:#fff;overflow:hidden;page-break-after:always}}.page:last-child{{page-break-after:auto}}.top-band{{position:absolute;top:0;left:0;width:100%;height:10mm;background:linear-gradient(90deg,#fff4ef 0%,#ff5a1f 58%,#242424 100%)}}footer{{position:absolute;left:9mm;right:9mm;bottom:0;height:11mm;border-top:.35mm solid #f4511e;background:#f1f1f1;padding:3.2mm 4mm 0;display:flex;justify-content:space-between;color:#666;font-size:7.5pt}}
.cover-inner{{padding:16mm 9mm 16mm}}.cover-header{{display:flex;justify-content:space-between;align-items:flex-start;height:30mm}}.logo{{width:48mm;height:auto}}.quote-id{{position:relative;width:54mm;padding-right:0;display:flex;flex-direction:column;align-items:flex-end;font-size:8.5pt;line-height:1.45}}.quote-id b{{color:#f4511e}}.party-grid .supplier{{position:relative}}.party-grid .stamp{{position:absolute;right:1mm;top:5.5mm;width:14mm;height:auto}}.title-block{{margin-top:7mm}}.title-block h1{{margin:0;font-size:25pt;line-height:1}}.title-block>b{{display:block;margin-top:3.5mm;color:#f4511e;font-size:8.5pt}}.rule{{height:.35mm;background:#f4511e;margin:3.5mm 0 3mm}}.title-block h2{{margin:0;font-size:17pt}}.party-grid{{display:grid;grid-template-columns:1fr 1.25fr;margin-top:8mm;border-bottom:.25mm solid #ddd}}.party-grid section{{min-height:18mm;border-top:.25mm solid #ccc;padding:2.4mm 1mm}}.party-grid small,.commercial-grid small{{display:block;color:#777;font-size:7.5pt;font-weight:700;margin-bottom:2mm}}.party-grid b{{font-size:9.5pt}}.party-grid p{{margin:0;font-size:8pt;line-height:1.55}}.party-grid em{{font-style:normal;color:#f4511e;font-weight:700;margin-right:2mm}}.cover-table-title{{display:flex;justify-content:space-between;align-items:flex-end;margin-top:4mm;margin-bottom:2mm;font-size:9pt}}.cover-table-title span{{color:#666;font-size:8pt;font-weight:600}}table{{border-collapse:collapse;width:100%;table-layout:fixed}}.cover-table{{font-size:8.3pt}}.cover-table th{{height:8mm;background:#272727;color:#fff}}.cover-table th:nth-child(1){{width:15%}}.cover-table th:nth-child(2){{width:27%}}.cover-table th:nth-child(3){{width:38%}}.cover-table th:nth-child(4){{width:20%}}.cover-table td{{height:7.2mm;border-bottom:.2mm solid #ddd;padding:1mm 2mm}}.cover-table td:first-child{{text-align:center;color:#f4511e;font-weight:700}}.cover-table td:last-child{{text-align:right}}.cover-table .adjust td{{background:#fff5f1}}.cover-table .adjust td:last-child{{color:#d93818;font-weight:700}}.grand-total{{display:grid;grid-template-columns:1fr 1.15fr;margin-top:4mm;border-top:.6mm solid #f4511e;height:15mm}}.grand-total span{{display:flex;align-items:center;justify-content:center;background:#272727;color:#fff;font-size:9pt;font-weight:700}}.grand-total b{{display:flex;align-items:center;justify-content:flex-end;padding-right:2mm;background:#fff2ec;color:#f4511e;font-size:19pt}}.vat-line{{display:flex;justify-content:space-between;height:8mm;align-items:center;border-bottom:.2mm solid #ccc;color:#666;font-size:8.5pt;padding:0 1mm}}.vat-line b{{color:#292929}}.commercial-grid{{position:absolute;left:9mm;right:9mm;bottom:25mm;display:grid;grid-template-columns:1fr 1fr}}.commercial-grid div{{border-top:.25mm solid #ccc;min-height:12mm;padding:2mm 1mm}}.commercial-grid b{{font-size:8pt}}
.detail-inner{{padding:14mm 8.5mm 15mm}}.detail-header{{height:21mm;display:flex;justify-content:space-between;align-items:flex-start}}.detail-header small{{font-size:8pt}}.detail-header h2{{font-size:13pt;margin:3mm 0 0}}.detail-meta{{display:flex;flex-direction:column;align-items:flex-end;font-size:8pt;line-height:1.7}}.detail-meta span{{font-weight:600}}.basis-line{{height:8mm;display:flex;align-items:center;justify-content:space-between;border-bottom:.5mm solid #f4511e;font-size:8pt}}.basis-line b{{color:#666}}.detail-table{{font-size:7.5pt}}.detail-table .c-code{{width:7.5%}}.detail-table .c-type{{width:9%}}.detail-table .c-name{{width:20%}}.detail-table .c-basis{{width:30.5%}}.detail-table .c-unit{{width:6%}}.detail-table .c-qty{{width:6%}}.detail-table .c-price{{width:10%}}.detail-table .c-amount{{width:11%}}.detail-table th{{height:8mm;background:#272727;color:#fff;border-right:.2mm solid #aaa;padding:1mm .8mm}}.detail-table th:last-child{{border-right:0}}.detail-table td{{height:6.3mm;border-bottom:.2mm solid #ddd;padding:.25mm 1mm;vertical-align:middle;line-height:1}}.detail-table td.code,.detail-table td.cost-cell,.detail-table td.unit,.detail-table td.qty{{text-align:center;white-space:nowrap}}.detail-table td.number{{text-align:right;white-space:nowrap}}.detail-table tr.category td{{background:#fde9e0;font-weight:700}}.detail-table tr.subcategory td{{background:#f3f0ee;font-weight:600}}.detail-table tr.category td.code,.detail-table tr.subcategory td.code{{color:#f4511e;font-weight:700}}.cost{{display:inline-block;min-width:12mm;padding:.55mm 1mm;border-radius:.7mm;font-size:6.7pt;font-weight:700}}.cost.material{{background:#fff0e8;color:#c83d12}}.cost.labor{{background:#e9f0f5;color:#35556b}}.cost.expense{{background:#eee;color:#555}}.cost.mixed{{background:#f3ece8;color:#5a4d47}}.final-grid{{display:grid;grid-template-columns:.85fr 1.15fr;gap:5mm;margin-top:4mm}}.final-grid h3{{font-size:8.5pt;margin:0 0 1.5mm}}.cost-summary,.total-summary{{border-top:.45mm solid #292929;padding-top:1.5mm}}.cost-summary dl{{display:grid;grid-template-columns:1fr 1fr;margin:0;font-size:7.7pt}}.cost-summary dt,.cost-summary dd{{margin:0;padding:1mm;border-bottom:.2mm solid #ddd}}.cost-summary dd{{text-align:right}}.total-summary>div{{display:flex;justify-content:space-between;padding:1mm;font-size:7.7pt;border-bottom:.2mm solid #ddd}}.total-summary .final{{background:#f4511e;color:#fff;font-weight:700;font-size:8.5pt}}.notes{{margin:3mm 0 0;padding:2mm 2mm 2mm 6mm;background:#f4f4f4;color:#555;font-size:6.8pt;line-height:1.35}}.notes li{{margin:.5mm 0}}
@media print{{html,body{{background:#fff}}.page{{margin:0}}}}
</style></head><body>{cover}{detail_pages}</body></html>"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--filename")
    args = parser.parse_args()

    data = json.loads(args.input.read_text(encoding="utf-8"))
    digest = content_hash(data)
    state, approved = approval_state(data, digest)
    if not approved:
        raise SystemExit(f"승인된 견적만 생성할 수 있습니다: {state}")
    if data.get("workflow", {}).get("delivery_format") != "html_pdf":
        raise SystemExit("workflow.delivery_format을 html_pdf로 선택해야 합니다.")

    result = calculate(data)
    if result["errors"]:
        raise SystemExit("견적 검증 실패: " + " / ".join(result["errors"]))
    totals = result["totals"]
    cover_line_total = (
        sum(category["amount"] for category in result["categories"])
        + totals["management"]
        + totals["profit"]
        + totals["adjustment"]
        + totals["negotiation"]
    )
    if cover_line_total != totals["final_supply"]:
        raise SystemExit(
            f"표지 합계 불일치: 구성 행 {cover_line_total:,}원 / 최종 공급가 {totals['final_supply']:,}원"
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    filename = args.filename or f"견적-{safe_filename(data['project']['title'])}-{data['quote']['quote_date'].replace('-', '')}.html"
    output = args.output_dir / filename
    output.write_text(render_html(data, result), encoding="utf-8")
    print(
        json.dumps(
            {
                "html": str(output),
                "hash": digest,
                "final_supply": result["totals"]["final_supply"],
                "vat_included": result["totals"]["vat_included"],
                "cover_line_total": cover_line_total,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
