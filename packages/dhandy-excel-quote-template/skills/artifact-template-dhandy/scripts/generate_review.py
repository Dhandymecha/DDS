"""Generate human-readable quotation review files from an approved-gate JSON draft."""

from __future__ import annotations

import argparse
import copy
import hashlib
import html
import json
import re
import sys
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


CODE_RE = re.compile(r"^[0-9]{2}\.[0-9]{2}$")
DEFAULT_RATES = {"junior": 350000, "intermediate": 400000, "senior": 450000}
COST_TYPE_ORDER = ("재료비", "인건비", "경비")


def money(value: int | Decimal) -> str:
    return f"{int(value):,}"


def percent(value: Decimal) -> str:
    return f"{value * 100:.2f}%"


def decimal(value: Any, default: str = "0") -> Decimal:
    if value is None:
        return Decimal(default)
    return Decimal(str(value))


def round_to(value: Decimal, unit: int) -> int:
    if unit < 1:
        raise ValueError("rounding unit must be at least 1")
    scaled = value / Decimal(unit)
    return int(scaled.quantize(Decimal("1"), rounding=ROUND_HALF_UP) * unit)


def combined_cost_type(items: list[dict[str, Any]]) -> str:
    present = {str(item.get("cost_type", "")) for item in items}
    return "·".join(value for value in COST_TYPE_ORDER if value in present)


def cost_badge(value: str) -> str:
    css_class = {"재료비": "material", "인건비": "labor", "경비": "expense"}.get(value, "mixed")
    return f'<span class="cost {css_class}">{html.escape(value)}</span>'


def content_hash(data: dict[str, Any]) -> str:
    payload = copy.deepcopy(data)
    payload.pop("workflow", None)
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def calculate(data: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    required = ("schema_version", "workflow", "quote", "client", "project", "categories", "charges")
    for key in required:
        if key not in data:
            errors.append(f"필수 필드 누락: {key}")

    if errors:
        return {"errors": errors, "warnings": warnings, "categories": [], "items": [], "totals": {}}

    if data.get("schema_version") != 1:
        errors.append("schema_version은 1이어야 합니다.")

    rates = DEFAULT_RATES | {key: int(value) for key, value in data.get("labor_rates", {}).items()}
    category_results: list[dict[str, Any]] = []
    item_results: list[dict[str, Any]] = []
    seen_codes: set[str] = set()

    for category in data.get("categories", []):
        code = str(category.get("code", ""))
        if not CODE_RE.match(code):
            errors.append(f"카테고리 코드 형식 오류: {code or '(빈 값)'}")
        if code in seen_codes:
            errors.append(f"중복 코드: {code}")
        seen_codes.add(code)

        category_total = 0
        items = category.get("items") or []
        if not items:
            errors.append(f"{code} {category.get('name', '')}: 하위 품목이 없습니다.")

        item_codes_in_category = {str(item.get("code", "")) for item in items}
        subcategory_results: list[dict[str, Any]] = []
        subcategory_for_item: dict[str, str] = {}
        for subcategory in category.get("subcategories") or []:
            subcategory_code = str(subcategory.get("code", ""))
            if not CODE_RE.match(subcategory_code):
                errors.append(f"소분류 코드 형식 오류: {subcategory_code or '(빈 값)'}")
            if subcategory_code in seen_codes:
                errors.append(f"중복 코드: {subcategory_code}")
            seen_codes.add(subcategory_code)

            subcategory_item_codes = [str(value) for value in subcategory.get("item_codes") or []]
            if not subcategory_item_codes:
                errors.append(f"{subcategory_code} {subcategory.get('name', '')}: 연결된 하위 품목이 없습니다.")
            for item_code in subcategory_item_codes:
                if item_code not in item_codes_in_category:
                    errors.append(f"{subcategory_code}: 존재하지 않는 하위 품목 코드 {item_code}")
                if item_code in subcategory_for_item:
                    errors.append(
                        f"{item_code}: 소분류 {subcategory_for_item[item_code]}와 {subcategory_code}에 중복 지정되었습니다."
                    )
                subcategory_for_item[item_code] = subcategory_code
            subcategory_results.append(
                {
                    "code": subcategory_code,
                    "name": str(subcategory.get("name", "")),
                    "basis": str(subcategory.get("basis", "")),
                    "item_codes": subcategory_item_codes,
                    "amount": 0,
                }
            )

        category_item_results: list[dict[str, Any]] = []

        for item in items:
            item_code = str(item.get("code", ""))
            if not CODE_RE.match(item_code):
                errors.append(f"품목 코드 형식 오류: {item_code or '(빈 값)'}")
            if item_code in seen_codes:
                errors.append(f"중복 코드: {item_code}")
            seen_codes.add(item_code)

            quantity = decimal(item.get("quantity"))
            if quantity < 0:
                errors.append(f"{item_code}: 수량은 음수일 수 없습니다.")

            labor_grade = item.get("labor_grade")
            unit_price = item.get("unit_price")
            if labor_grade:
                if labor_grade not in rates:
                    errors.append(f"{item_code}: 알 수 없는 인건비 등급 {labor_grade}")
                    resolved_price = 0
                else:
                    resolved_price = rates[labor_grade]
                    if unit_price is not None and int(unit_price) != resolved_price:
                        errors.append(
                            f"{item_code}: 인건비 단가 {money(unit_price)}원이 기준표 {money(resolved_price)}원과 다릅니다."
                        )
            elif unit_price is None:
                errors.append(f"{item_code}: 단가 또는 인건비 등급이 필요합니다.")
                resolved_price = 0
            else:
                resolved_price = int(unit_price)

            amount = round_to(quantity * Decimal(resolved_price), 1)
            declared = item.get("declared_amount")
            if declared is not None and int(declared) != amount:
                errors.append(
                    f"{item_code}: 기재 금액 {money(declared)}원과 계산 금액 {money(amount)}원이 다릅니다."
                )

            requested_cost_type = item.get("cost_type")
            if requested_cost_type and requested_cost_type not in COST_TYPE_ORDER:
                errors.append(f"{item_code}: 알 수 없는 비용 구분 {requested_cost_type}")
            resolved_cost_type = requested_cost_type or ("인건비" if labor_grade else "재료비")

            category_total += amount
            item_result = {
                "category_code": code,
                "subcategory_code": subcategory_for_item.get(item_code, ""),
                "code": item_code,
                "name": str(item.get("name", "")),
                "basis": str(item.get("basis", "")),
                "unit": str(item.get("unit", "")),
                "quantity": quantity,
                "unit_price": resolved_price,
                "amount": amount,
                "labor_grade": labor_grade,
                "cost_type": resolved_cost_type,
                "note": item.get("note") or "",
            }
            category_item_results.append(item_result)
            item_results.append(item_result)

        for subcategory in subcategory_results:
            subcategory_items = [
                item for item in category_item_results if item["subcategory_code"] == subcategory["code"]
            ]
            subcategory["amount"] = sum(item["amount"] for item in subcategory_items)
            subcategory["cost_type"] = combined_cost_type(subcategory_items)

        declared_category = category.get("declared_amount")
        if declared_category is not None and int(declared_category) != category_total:
            errors.append(
                f"{code}: 기재 소계 {money(declared_category)}원과 계산 소계 {money(category_total)}원이 다릅니다."
            )
        category_results.append(
            {
                "code": code,
                "name": str(category.get("name", "")),
                "basis": str(category.get("basis", "")),
                "amount": category_total,
                "cost_type": combined_cost_type(category_item_results),
                "subcategories": subcategory_results,
            }
        )

    direct = sum(category["amount"] for category in category_results)
    category_amounts = {category["code"]: category["amount"] for category in category_results}
    charges = data.get("charges", {})
    management_rate = decimal(charges.get("management_rate"))
    profit_rate = decimal(charges.get("profit_rate"))
    if management_rate < 0 or profit_rate < 0:
        errors.append("일반관리비율과 이윤율은 음수일 수 없습니다.")

    management_base_codes = charges.get("management_base_codes") or []
    if management_base_codes:
        unknown_codes = [code for code in management_base_codes if code not in category_amounts]
        if unknown_codes:
            errors.append("일반관리비 적용 대상에 없는 카테고리가 포함되어 있습니다: " + ", ".join(unknown_codes))
        management_base = sum(category_amounts.get(code, 0) for code in management_base_codes)
    else:
        management_base = direct
    management_excluded_codes = [
        code for code in category_amounts if management_base_codes and code not in management_base_codes
    ]

    management = round_to(
        Decimal(management_base) * management_rate,
        int(charges.get("management_round_to", 1)),
    )
    profit_base_name = charges.get("profit_base", "direct_plus_management")
    if profit_base_name == "direct":
        profit_base = direct
    elif profit_base_name == "direct_plus_management":
        profit_base = direct + management
    elif profit_base_name == "management_base_plus_management":
        profit_base = management_base + management
    else:
        errors.append(f"알 수 없는 이윤 산정 기준: {profit_base_name}")
        profit_base = direct + management
    profit = round_to(
        Decimal(profit_base) * profit_rate,
        int(charges.get("profit_round_to", 1000)),
    )

    adjustment = int(charges.get("adjustment", 0))
    negotiation = int(charges.get("negotiation", 0))
    if adjustment > 0:
        errors.append("견적 단위 조정은 0 이하만 허용됩니다.")
    if negotiation > 0:
        errors.append("협의 할인은 0 이하만 허용됩니다.")

    calculated = direct + management + profit
    final_supply = calculated + adjustment + negotiation
    if final_supply < 0:
        errors.append("최종 공급가는 음수일 수 없습니다.")
    vat_rate = decimal(data.get("quote", {}).get("vat_rate", 0.1))
    vat = round_to(Decimal(final_supply) * vat_rate, 1)
    vat_included = final_supply + vat
    cost_breakdown = {
        value: sum(item["amount"] for item in item_results if item["cost_type"] == value)
        for value in COST_TYPE_ORDER
    }
    cost_breakdown["경비"] += management

    target = data.get("quote", {}).get("target_supply_price")
    if target is not None and int(target) != final_supply:
        errors.append(
            f"목표 공급가 {money(target)}원과 계산 공급가 {money(final_supply)}원이 다릅니다."
        )
    if final_supply % 1000 != 0:
        warnings.append("최종 공급가가 000원 단위로 끝나지 않습니다.")
    if adjustment < -999:
        warnings.append("견적 단위 조정 절대값이 999원을 초과합니다. 상업적 할인인지 확인하십시오.")

    return {
        "errors": errors,
        "warnings": warnings,
        "rates": rates,
        "categories": category_results,
        "items": item_results,
        "totals": {
            "direct": direct,
            "management_base": management_base,
            "management_base_codes": management_base_codes,
            "management_excluded_codes": management_excluded_codes,
            "management_rate": str(management_rate),
            "management": management,
            "profit_rate": str(profit_rate),
            "profit_base": profit_base_name,
            "profit_base_amount": profit_base,
            "profit": profit,
            "calculated": calculated,
            "adjustment": adjustment,
            "negotiation": negotiation,
            "final_supply": final_supply,
            "vat_rate": str(vat_rate),
            "vat": vat,
            "vat_included": vat_included,
            "cost_breakdown": cost_breakdown,
        },
    }


def approval_state(data: dict[str, Any], digest: str) -> tuple[str, bool]:
    workflow = data.get("workflow", {})
    if workflow.get("status") == "approved" and workflow.get("approved_hash") == digest:
        return "승인 완료", True
    if workflow.get("status") == "approved":
        return "승인 후 변경됨 - 재승인 필요", False
    return "검토 대기", False


def render_markdown(data: dict[str, Any], result: dict[str, Any], digest: str) -> str:
    state, approved = approval_state(data, digest)
    delivery_format = data.get("workflow", {}).get("delivery_format")
    delivery_label = {
        "html_pdf": "HTML + PDF (빠른 출력)",
        "excel_pdf": "Excel + PDF (편집 가능)",
    }.get(delivery_format, "미선택")
    totals = result["totals"]
    excluded_categories = [
        category
        for category in result["categories"]
        if category["code"] in totals.get("management_excluded_codes", [])
    ]
    excluded_label = ", ".join(
        f"{category['code']} {category['name']}" for category in excluded_categories
    )
    lines = [
        f"# {data['project']['title']}",
        "",
        f"- 상태: **{state}**",
        f"- 검토 해시: `{digest[:12]}`",
        f"- 고객사: {data['client']['company']} / {data['client']['recipient']}",
        f"- 견적번호: {data['quote']['quote_no']}",
        f"- 견적일자: {data['quote']['quote_date']}",
        f"- 출력 형식: **{delivery_label}**",
        f"- 프로젝트 범위: {data['project']['scope']}",
        "",
        "## 상세 내역",
        "",
        "| 코드 | 비용 구분 | 품목 | 규격 및 산출 근거 | 단위 | 수량 | 단가 | 금액 |",
        "|---|---|---|---|---:|---:|---:|---:|",
    ]
    items_by_category: dict[str, list[dict[str, Any]]] = {}
    for item in result["items"]:
        items_by_category.setdefault(item["category_code"], []).append(item)
    for category in result["categories"]:
        lines.append(
            f"| **{category['code']}** | **{category['cost_type']}** | **{category['name']}** | {category['basis']} |  |  |  | **{money(category['amount'])}** |"
        )
        category_items = items_by_category.get(category["code"], [])
        rendered_item_codes: set[str] = set()
        for subcategory in category.get("subcategories", []):
            lines.append(
                f"| **{subcategory['code']}** | **{subcategory['cost_type']}** | **{subcategory['name']}** | {subcategory['basis']} |  |  |  | **{money(subcategory['amount'])}** |"
            )
            for item in category_items:
                if item["subcategory_code"] != subcategory["code"]:
                    continue
                rendered_item_codes.add(item["code"])
                quantity = f"{item['quantity']:g}"
                lines.append(
                    f"| {item['code']} | {item['cost_type']} | {item['name']} | {item['basis']} | {item['unit']} | {quantity} | {money(item['unit_price'])} | {money(item['amount'])} |"
                )
        for item in category_items:
            if item["code"] in rendered_item_codes:
                continue
            quantity = f"{item['quantity']:g}"
            lines.append(
                f"| {item['code']} | {item['cost_type']} | {item['name']} | {item['basis']} | {item['unit']} | {quantity} | {money(item['unit_price'])} | {money(item['amount'])} |"
            )

    lines.extend(
        [
            f"| **70.00** | **경비·이윤** | **일반관리비 및 기업이윤** | 실험 기자재 비용 제외 후 산정 |  |  |  | **{money(totals['management'] + totals['profit'])}** |",
            f"| 70.01 | 경비 | 일반관리비 및 간접 제조비 | 설비·제작·개발비 기준 7% / 실험 기자재 비용 제외 | % | 7% |  | {money(totals['management'])} |",
            f"| 70.02 | 이윤 | 기업이윤 | 설비·제작·개발비와 관리비 기준 10% / 실험 기자재 비용 제외 | % | 10% |  | {money(totals['profit'])} |",
        ]
    )

    lines.extend(
        [
            "",
            "## 금액 검증",
            "",
            f"- 재료비: **{money(totals['cost_breakdown']['재료비'])}원**",
            f"- 인건비: **{money(totals['cost_breakdown']['인건비'])}원**",
            f"- 경비: **{money(totals['cost_breakdown']['경비'])}원** (구매 관리 및 일반관리비 포함)",
            f"- 기업이윤: **{money(totals['profit'])}원**",
            f"- 직접비: **{money(totals['direct'])}원**",
            f"- 일반관리비 {percent(decimal(totals['management_rate']))}: **{money(totals['management'])}원** (산정 기준 {money(totals['management_base'])}원)",
            f"- 기업이윤 {percent(decimal(totals['profit_rate']))}: **{money(totals['profit'])}원** (산정 기준 {money(totals['profit_base_amount'])}원)",
            f"- 산정 기준 안내: 일반관리비 및 기업이윤은 **{excluded_label} 비용을 제외**했습니다." if excluded_label else "",
            f"- 견적 단위 조정: **{money(totals['adjustment'])}원**",
            f"- 협의 할인: **{money(totals['negotiation'])}원**",
            f"- 최종 공급가: **{money(totals['final_supply'])}원**",
            f"- VAT 포함 금액: **{money(totals['vat_included'])}원**",
            "",
            "## 자동 검증",
            "",
        ]
    )
    if not result["errors"]:
        lines.append("- OK: 금액 및 필수 항목 검증 통과")
    for message in result["errors"]:
        lines.append(f"- ERROR: {message}")
    for message in result["warnings"]:
        lines.append(f"- WARNING: {message}")
    if data.get("assumptions"):
        lines.extend(["", "## 전제 및 비고", ""])
        lines.extend(f"- {item}" for item in data["assumptions"])
    if approved:
        lines.extend(["", "이 초안은 현재 내용 해시 기준으로 승인되었습니다."])
    else:
        lines.extend(["", "이 초안은 사용자 승인 전이며 Excel/PDF를 생성하지 않습니다."])
    return "\n".join(lines) + "\n"


def render_html(data: dict[str, Any], result: dict[str, Any], digest: str) -> str:
    state, approved = approval_state(data, digest)
    delivery_format = data.get("workflow", {}).get("delivery_format")
    delivery_label = {
        "html_pdf": "HTML + PDF · 빠른 출력",
        "excel_pdf": "Excel + PDF · 편집 가능",
    }.get(delivery_format, "출력 형식 미선택")
    state_class = "approved" if approved else "draft"
    if "변경됨" in state:
        state_class = "stale"
    totals = result["totals"]
    direct = max(1, totals["direct"])
    excluded_categories = [
        category
        for category in result["categories"]
        if category["code"] in totals.get("management_excluded_codes", [])
    ]
    excluded_label = ", ".join(
        f"{category['code']} {category['name']}" for category in excluded_categories
    )
    excluded_amount = sum(category["amount"] for category in excluded_categories)
    exclusion_note = ""
    if excluded_label:
        exclusion_note = (
            f"일반관리비 및 기업이윤은 {excluded_label} 비용 "
            f"({money(excluded_amount)}원)을 제외해 산정했습니다."
        )
    items_by_category: dict[str, list[dict[str, Any]]] = {}
    for item in result["items"]:
        items_by_category.setdefault(item["category_code"], []).append(item)

    table_rows = []
    share_rows = []
    for category in result["categories"]:
        share = category["amount"] / direct * 100
        share_rows.append(
            f'<div class="share"><span>{html.escape(category["name"])}</span><div><i style="width:{share:.2f}%"></i></div><b>{share:.1f}%</b></div>'
        )
        table_rows.append(
            "<tr class=\"category\">"
            f"<td>{html.escape(category['code'])}</td><td>{cost_badge(category['cost_type'])}</td><td>{html.escape(category['name'])}</td>"
            f"<td>{html.escape(category['basis'])}</td><td></td><td></td><td></td>"
            f"<td>{money(category['amount'])}</td></tr>"
        )
        category_items = items_by_category.get(category["code"], [])
        rendered_item_codes: set[str] = set()
        for subcategory in category.get("subcategories", []):
            table_rows.append(
                "<tr class=\"subcategory\">"
                f"<td>{html.escape(subcategory['code'])}</td><td>{cost_badge(subcategory['cost_type'])}</td><td>{html.escape(subcategory['name'])}</td>"
                f"<td>{html.escape(subcategory['basis'])}</td><td></td><td></td><td></td>"
                f"<td>{money(subcategory['amount'])}</td></tr>"
            )
            for item in category_items:
                if item["subcategory_code"] != subcategory["code"]:
                    continue
                rendered_item_codes.add(item["code"])
                quantity = f"{item['quantity']:g}"
                table_rows.append(
                    "<tr>"
                    f"<td>{html.escape(item['code'])}</td><td>{cost_badge(item['cost_type'])}</td><td>{html.escape(item['name'])}</td>"
                    f"<td>{html.escape(item['basis'])}</td><td>{html.escape(item['unit'])}</td>"
                    f"<td>{quantity}</td><td>{money(item['unit_price'])}</td><td>{money(item['amount'])}</td>"
                    "</tr>"
                )
        for item in category_items:
            if item["code"] in rendered_item_codes:
                continue
            quantity = f"{item['quantity']:g}"
            table_rows.append(
                "<tr>"
                f"<td>{html.escape(item['code'])}</td><td>{cost_badge(item['cost_type'])}</td><td>{html.escape(item['name'])}</td>"
                f"<td>{html.escape(item['basis'])}</td><td>{html.escape(item['unit'])}</td>"
                f"<td>{quantity}</td><td>{money(item['unit_price'])}</td><td>{money(item['amount'])}</td>"
                "</tr>"
            )

    table_rows.extend(
        [
            "<tr class=\"category\">"
            f"<td>70.00</td><td>{cost_badge('경비·이윤')}</td><td>일반관리비 및 기업이윤</td>"
            f"<td>실험 기자재 비용 제외 후 산정</td><td></td><td></td><td></td><td>{money(totals['management'] + totals['profit'])}</td></tr>",
            "<tr>"
            f"<td>70.01</td><td>{cost_badge('경비')}</td><td>일반관리비 및 간접 제조비</td>"
            f"<td>설비·제작·개발비 기준 7% / 실험 기자재 비용 제외</td><td>%</td><td>7%</td><td></td><td>{money(totals['management'])}</td></tr>",
            "<tr>"
            f"<td>70.02</td><td>{cost_badge('이윤')}</td><td>기업이윤</td>"
            f"<td>설비·제작·개발비와 관리비 기준 10% / 실험 기자재 비용 제외</td><td>%</td><td>10%</td><td></td><td>{money(totals['profit'])}</td></tr>",
        ]
    )

    checks = []
    if not result["errors"]:
        checks.append('<li class="ok">금액 및 필수 항목 검증 통과</li>')
    checks.extend(f'<li class="error">{html.escape(message)}</li>' for message in result["errors"])
    checks.extend(f'<li class="warning">{html.escape(message)}</li>' for message in result["warnings"])
    assumptions = "".join(f"<li>{html.escape(item)}</li>" for item in data.get("assumptions", []))
    commercial = data.get("commercial", {})

    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(data['project']['title'])} - 견적 검토</title>
<style>
:root{{--orange:#f4511e;--ink:#262626;--muted:#6b6b6b;--line:#dedede;--pale:#fff2ec;--paper:#fff;--bg:#f4f5f6}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--ink);font-family:Pretendard,"Noto Sans KR",Arial,sans-serif;font-size:14px;line-height:1.55}}
.page{{max-width:1180px;margin:28px auto;background:var(--paper);box-shadow:0 4px 24px #00000014}}
.bar{{height:20px;background:linear-gradient(90deg,#fff2ec,#f4511e 58%,#242424)}}
header{{padding:30px 38px 24px;border-bottom:1px solid var(--line)}} h1{{margin:8px 0 8px;font-size:28px;letter-spacing:0}}
.eyebrow{{font-weight:700;color:var(--orange);font-size:12px}} .meta{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:20px}}
.meta div,.card{{border-top:2px solid var(--ink);padding:10px 0}} .meta small,.card small{{display:block;color:var(--muted);font-size:12px}}
.status{{display:inline-block;padding:5px 10px;font-weight:700;font-size:12px}} .status.draft{{background:#fff1c9;color:#765500}} .status.approved{{background:#dff5e7;color:#12652e}} .status.stale{{background:#fde3e3;color:#9a1e1e}}
main{{padding:28px 38px 40px}} h2{{font-size:18px;margin:30px 0 12px}} .cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:18px}}
.card strong{{display:block;font-size:20px;margin-top:4px}} .card.accent{{border-color:var(--orange)}} .card.accent strong{{color:var(--orange)}}
table{{width:100%;border-collapse:collapse;font-size:13px}} th{{background:#262626;color:#fff;padding:10px 8px;text-align:center}} td{{border-bottom:1px solid var(--line);padding:8px;vertical-align:top}}
td:nth-child(1),td:nth-child(2),td:nth-child(5),td:nth-child(6){{text-align:center;white-space:nowrap}} td:nth-child(7),td:nth-child(8){{text-align:right;white-space:nowrap}}
 tr.category td{{background:var(--pale);font-weight:700;border-color:#ffc6b1}} tr.subcategory td{{background:#f3f0ee;font-weight:700;color:#4a4a4a;border-color:#e5d7d1}} tr.subcategory td:first-child{{color:var(--orange)}} .grid{{display:grid;grid-template-columns:1fr 1fr;gap:28px}}
 .cost{{display:inline-block;min-width:48px;padding:2px 6px;border-radius:2px;font-size:11px;font-weight:700}} .cost.material{{background:#fff0e8;color:#c83d12}} .cost.labor{{background:#e9f0f5;color:#35556b}} .cost.expense{{background:#eeeeee;color:#525252}} .cost.mixed{{background:#f3ece8;color:#5a4d47}}
 .charge-note{{margin:14px 0 0;padding:9px 12px;background:#f5f5f5;border-left:3px solid var(--orange);color:#4f4f4f;font-size:13px}}
.share{{display:grid;grid-template-columns:170px 1fr 52px;gap:10px;align-items:center;margin:9px 0}} .share div{{height:8px;background:#ececec}} .share i{{display:block;height:100%;background:var(--orange)}} .share b{{text-align:right}}
ul.checks{{list-style:none;padding:0}} .checks li{{padding:7px 10px;margin:6px 0;background:#f3f3f3}} .checks .ok{{border-left:4px solid #2c9a50}} .checks .error{{border-left:4px solid #c52b2b}} .checks .warning{{border-left:4px solid #db8d00}}
footer{{padding:18px 38px;background:#efefef;color:var(--muted);font-size:12px;border-top:2px solid var(--orange)}}
@media(max-width:800px){{.page{{margin:0}} header,main{{padding-left:18px;padding-right:18px}} .meta,.cards,.grid{{grid-template-columns:1fr}} .table-wrap{{overflow:auto}}}}
</style></head><body><div class="page"><div class="bar"></div><header>
<div class="eyebrow">QUOTATION REVIEW / {html.escape(data['quote']['quote_no'])}</div>
<h1>{html.escape(data['project']['title'])}</h1><span class="status {state_class}">{html.escape(state)}</span>
<div class="meta"><div><small>CLIENT</small><b>{html.escape(data['client']['company'])}</b><br>{html.escape(data['client']['recipient'])}</div>
<div><small>PROJECT SCOPE</small>{html.escape(data['project']['scope'])}</div>
<div><small>OUTPUT / REVIEW HASH</small>{html.escape(delivery_label)}<br><code>{digest[:12]}</code> · {html.escape(data['quote']['quote_date'])}</div></div></header><main>
<div class="cards"><div class="card"><small>직접비</small><strong>{money(totals['direct'])}원</strong></div>
 <div class="card"><small>일반관리비 {percent(decimal(totals['management_rate']))} · 실험 기자재 제외</small><strong>{money(totals['management'])}원</strong></div>
 <div class="card"><small>기업이윤 {percent(decimal(totals['profit_rate']))} · 실험 기자재 제외</small><strong>{money(totals['profit'])}원</strong></div>
 <div class="card accent"><small>최종 공급가 / VAT 별도</small><strong>{money(totals['final_supply'])}원</strong></div></div>
 {f'<p class="charge-note">산정 기준 안내: {html.escape(exclusion_note)}</p>' if exclusion_note else ''}
<h2>상세 견적 내역</h2><div class="table-wrap"><table><thead><tr><th>코드</th><th>비용 구분</th><th>품목</th><th>규격 및 산출 근거</th><th>단위</th><th>수량</th><th>단가</th><th>금액</th></tr></thead><tbody>{''.join(table_rows)}</tbody></table></div>
<div class="grid"><section><h2>견적 구성 비중</h2>{''.join(share_rows)}</section><section><h2>금액 검증</h2>
<table><tbody><tr><td>재료비</td><td>{money(totals['cost_breakdown']['재료비'])}</td></tr><tr><td>인건비</td><td>{money(totals['cost_breakdown']['인건비'])}</td></tr><tr><td>경비</td><td>{money(totals['cost_breakdown']['경비'])}</td></tr><tr><td>기업이윤</td><td>{money(totals['profit'])}</td></tr><tr><td>산출 금액</td><td>{money(totals['calculated'])}</td></tr><tr><td>견적 단위 조정</td><td>{money(totals['adjustment'])}</td></tr>
<tr><td>협의 할인</td><td>{money(totals['negotiation'])}</td></tr><tr class="category"><td>최종 공급가</td><td>{money(totals['final_supply'])}</td></tr>
<tr><td>VAT 포함 금액</td><td>{money(totals['vat_included'])}</td></tr></tbody></table></section></div>
<div class="grid"><section><h2>자동 검증</h2><ul class="checks">{''.join(checks)}</ul></section><section><h2>계약 조건</h2>
<ul><li>결제 조건: {html.escape(commercial.get('payment_terms', '별도 협의'))}</li><li>납기: {html.escape(commercial.get('delivery', '별도 협의'))}</li>
<li>설치 장소: {html.escape(commercial.get('installation', '별도 협의'))}</li></ul>{('<h2>전제 및 비고</h2><ul>'+assumptions+'</ul>') if assumptions else ''}</section></div>
</main><footer>검토 상태: {html.escape(state)} · 승인 전에는 Excel/PDF를 생성하지 않습니다.</footer></div></body></html>"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--approve", action="store_true")
    parser.add_argument("--approved-by", default="user")
    parser.add_argument("--require-approved", action="store_true")
    args = parser.parse_args()

    data = json.loads(args.input.read_text(encoding="utf-8"))
    digest = content_hash(data)
    result = calculate(data)
    if not result["totals"]:
        print(json.dumps({"errors": result["errors"]}, ensure_ascii=False))
        raise SystemExit(1)

    if args.approve:
        if result["errors"]:
            raise SystemExit("검증 오류가 있어 승인할 수 없습니다: " + " | ".join(result["errors"]))
        workflow = data.setdefault("workflow", {})
        workflow.update(
            {
                "status": "approved",
                "approved_hash": digest,
                "approved_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
                "approved_by": args.approved_by,
            }
        )
        args.input.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    state, approved = approval_state(data, digest)
    if args.require_approved and not approved:
        raise SystemExit(f"승인 검증 실패: {state}; current_hash={digest[:12]}")

    output_dir = args.output_dir or args.input.parent
    output_dir.mkdir(parents=True, exist_ok=True)
    markdown_path = output_dir / "quote-review.md"
    html_path = output_dir / "quote-review.html"
    summary_path = output_dir / "quote-review.summary.json"

    markdown_path.write_text(render_markdown(data, result, digest), encoding="utf-8")
    html_path.write_text(render_html(data, result, digest), encoding="utf-8")
    summary = {
        "schema_version": 1,
        "content_hash": digest,
        "content_hash_short": digest[:12],
        "approval_state": state,
        "approved": approved,
        "quote_no": data["quote"]["quote_no"],
        "project_title": data["project"]["title"],
        "categories": result["categories"],
        "totals": result["totals"],
        "validation": {"errors": result["errors"], "warnings": result["warnings"]},
    }
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "html": str(html_path.resolve()),
                "markdown": str(markdown_path.resolve()),
                "summary": str(summary_path.resolve()),
                "hash": digest,
                "approval_state": state,
                "errors": len(result["errors"]),
                "warnings": len(result["warnings"]),
                "final_supply": result["totals"].get("final_supply"),
            },
            ensure_ascii=False,
        )
    )
    if result["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
