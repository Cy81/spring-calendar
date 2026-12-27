#!/usr/bin/env python3
"""把 YAML 数据构建成静态 JSON、JS 和 iCalendar 文件。"""

from __future__ import annotations

import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data/companies.yaml"
PUBLIC_DIR = ROOT / "public"


def _as_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _date_value(value: Any) -> str:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return str(value) if value is not None else ""


def _json_safe(value: Any) -> Any:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    return value


def escape_ical_text(value: Any) -> str:
    """转义 RFC 5545 文本字段。"""
    text = "" if value is None else str(value)
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n")


def _fold_line(line: str) -> list[str]:
    """按 UTF-8 字节折行，续行首字符为空格。"""
    if len(line.encode("utf-8")) <= 75:
        return [line]
    result: list[str] = []
    remaining = line
    first = True
    while remaining:
        limit = 75 if first else 74
        chunk = ""
        used = 0
        for char in remaining:
            size = len(char.encode("utf-8"))
            if used + size > limit:
                break
            chunk += char
            used += size
        if not chunk:
            raise ValueError("无法按 UTF-8 字节折行")
        result.append(chunk if first else " " + chunk)
        remaining = remaining[len(chunk) :]
        first = False
    return result


def _format_date(value: Any) -> str:
    return _as_date(value).strftime("%Y%m%d")


def _end_exclusive(start: Any, end: Any) -> str:
    end_date = _as_date(end) if end not in (None, "") else _as_date(start)
    return (end_date + timedelta(days=1)).strftime("%Y%m%d")


def _description(company: dict[str, Any]) -> str:
    positions = "、".join(str(item) for item in company.get("positions", [])) or "未提供"
    cities = "、".join(str(item) for item in company.get("cities", [])) or "未提供"
    referral = str(company.get("referral_code") or "未提供")
    referral_note = str(company.get("referral_note") or "")
    if referral_note:
        referral = f"{referral}（{referral_note}）"
    values = [
        f"批次：{company.get('batch', '')}",
        f"招聘季：{company.get('season', '')}",
        f"岗位：{positions}",
        f"城市：{cities}",
        f"内推码：{referral}",
        f"备注：{company.get('note', '')}",
        f"投递链接：{company.get('apply_url') or '未提供'}",
        f"数据更新时间：{company.get('updated_at', '')}",
    ]
    return "\n".join(values)


def _alarm_lines() -> list[str]:
    return ["BEGIN:VALARM", "TRIGGER:-P1D", "ACTION:DISPLAY", "DESCRIPTION:招聘提醒", "END:VALARM"]


def _event_lines(company: dict[str, Any], meta: dict[str, Any], event: dict[str, Any] | None = None, event_index: int = 0) -> list[str]:
    company_id = str(company["id"])
    company_name = str(company["company"])
    if event is None:
        uid = f"{company_id}@spring-calendar.local"
        summary = f"{company_name} {meta.get('year', 2027)} 校园招聘（{company.get('batch', '')}）"
        dtstart = _format_date(company["start_date"])
        dtend = _end_exclusive(company["start_date"], company.get("end_date", ""))
        description = _description(company)
    else:
        uid = f"{company_id}-event-{event_index}@spring-calendar.local"
        summary = f"{company_name}：{event.get('title', '')}"
        dtstart = _format_date(event["date"])
        dtend = (_as_date(event["date"]) + timedelta(days=1)).strftime("%Y%m%d")
        description = _description(company)
    stamp = _as_date(meta.get("updated_at", date.today())).strftime("%Y%m%dT000000Z")
    lines = [
        "BEGIN:VEVENT",
        f"UID:{escape_ical_text(uid)}",
        f"DTSTAMP:{stamp}",
        f"DTSTART;VALUE=DATE:{dtstart}",
        f"DTEND;VALUE=DATE:{dtend}",
        f"SUMMARY:{escape_ical_text(summary)}",
        f"DESCRIPTION:{escape_ical_text(description)}",
        *_alarm_lines(),
        "END:VEVENT",
    ]
    return lines


def build_ics(companies: Iterable[dict[str, Any]], meta: dict[str, Any]) -> str:
    """生成包含给定公司和事件的 iCalendar 字符串。"""
    lines = [
        "BEGIN:VCALENDAR",
        "PRODID:-//Spring Calendar//2027 Campus//CN",
        "VERSION:2.0",
        "CALSCALE:GREGORIAN",
        f"X-WR-CALNAME:{escape_ical_text(meta.get('title', '2027 春招时间线'))}",
        f"X-WR-TIMEZONE:Asia/Shanghai",
        f"X-WR-CALDESC:{escape_ical_text(meta.get('disclaimer', ''))}",
    ]
    for company in companies:
        lines.extend(_event_lines(company, meta))
        for event_index, event in enumerate(company.get("events", []), start=1):
            lines.extend(_event_lines(company, meta, event, event_index))
    lines.append("END:VCALENDAR")
    folded: list[str] = []
    for line in lines:
        folded.extend(_fold_line(line))
    return "\r\n".join(folded) + "\r\n"


def load_data(path: str | Path = DATA_PATH) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        return _json_safe(yaml.safe_load(handle) or {})


def build_files(data: dict[str, Any], output_dir: str | Path = PUBLIC_DIR) -> dict[str, Path]:
    output = Path(output_dir)
    ics_dir = output / "ics"
    ics_dir.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    meta = data.get("meta", {})
    companies = data.get("companies", [])
    data_json = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    data_json_path = output / "data.json"
    data_json_path.write_text(data_json, encoding="utf-8")
    data_js_path = output / "data.js"
    data_js_path.write_text(f"window.__SPRING_DATA__ = {data_json};", encoding="utf-8")
    calendar = build_ics(companies, meta)
    calendar_path = output / "calendar.ics"
    calendar_path.write_bytes(calendar.encode("utf-8"))
    for company in companies:
        company_ics = build_ics([company], meta)
        (ics_dir / f"{company['id']}.ics").write_bytes(company_ics.encode("utf-8"))
    return {"data_json": data_json_path, "data_js": data_js_path, "calendar": calendar_path, "ics_dir": ics_dir}


def main() -> int:
    data = load_data()
    paths = build_files(data)
    companies = data.get("companies", [])
    events = sum(len(company.get("events", [])) for company in companies)
    print(f"公司数：{len(companies)}")
    print(f"事件总数：{events}")
    for name, path in paths.items():
        print(f"{name}：{path.relative_to(ROOT)}")
    print(f"ics 文件：{len(companies)} 个，目录 {paths['ics_dir'].relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
