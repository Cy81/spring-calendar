#!/usr/bin/env python3
"""校验春招时间线 YAML 数据。"""

from __future__ import annotations

import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

import yaml

SEASONS = {"春招", "秋招", "暑期实习", "日常实习"}
BATCHES = {"提前批", "正式批", "滚动招聘", "实习"}
SOURCE_TYPES = {"官方", "高校就业网", "新闻媒体", "其他"}
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CODE_RE = re.compile(r"^[A-Z0-9]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def load_data(path: str | Path = "data/companies.yaml") -> dict[str, Any]:
    """从 YAML 文件读取数据。"""
    with Path(path).open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    return data if isinstance(data, dict) else {}


def _parse_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not DATE_RE.fullmatch(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _date_label(value: Any) -> str:
    return value.isoformat() if isinstance(value, (date, datetime)) else str(value)


def validate_data(data: dict[str, Any]) -> list[str]:
    """返回所有数据错误。空列表表示校验通过。"""
    errors: list[str] = []
    companies = data.get("companies") if isinstance(data, dict) else None
    if not isinstance(companies, list):
        return ["companies 必须是列表"]

    seen_ids: set[str] = set()
    required = (
        "id",
        "company",
        "industry",
        "season",
        "batch",
        "start_date",
        "source_url",
        "source_type",
        "verified",
        "updated_at",
    )
    for index, item in enumerate(companies, start=1):
        if not isinstance(item, dict):
            errors.append(f"第{index}条：记录必须是对象")
            continue
        item_id = item.get("id", "")
        label = f"第{index}条（{item_id or '无 id'}）"
        for field in required:
            if field not in item or item[field] in (None, ""):
                errors.append(f"{label}：缺少必填字段 {field}")

        if not isinstance(item_id, str) or not ID_RE.fullmatch(item_id):
            errors.append(f"{label}：id 格式不合法")
        elif item_id in seen_ids:
            errors.append(f"{label}：id 重复")
        else:
            seen_ids.add(item_id)

        for field, allowed in (("season", SEASONS), ("batch", BATCHES), ("source_type", SOURCE_TYPES)):
            if item.get(field) not in allowed:
                errors.append(f"{label}：{field} 枚举值不合法")
        if type(item.get("verified")) is not bool:
            errors.append(f"{label}：verified 必须是 bool")

        start = _parse_date(item.get("start_date"))
        if start is None:
            errors.append(f"{label}：start_date 日期格式或日期值不合法")
        end_value = item.get("end_date", "")
        end = None
        if end_value not in (None, ""):
            end = _parse_date(end_value)
            if end is None:
                errors.append(f"{label}：end_date 日期格式或日期值不合法")
            elif start is not None and end < start:
                errors.append(f"{label}：end_date < start_date")

        for field in ("apply_url", "source_url"):
            value = item.get(field, "")
            if value and (not isinstance(value, str) or not value.startswith(("http://", "https://"))):
                errors.append(f"{label}：{field} 必须以 http:// 或 https:// 开头")

        referral = item.get("referral_code", "")
        if referral:
            if not isinstance(referral, str) or not 4 <= len(referral) <= 24 or not CODE_RE.fullmatch(referral):
                errors.append(f"{label}：referral_code 只能包含大写字母和数字，长度需为 4~24")

        events = item.get("events", [])
        if not isinstance(events, list):
            errors.append(f"{label}：events 必须是列表")
            events = []
        for event_index, event in enumerate(events, start=1):
            event_label = f"{label} events[{event_index}]"
            if not isinstance(event, dict):
                errors.append(f"{event_label}：事件必须是对象")
                continue
            event_date = _parse_date(event.get("date"))
            if event_date is None:
                errors.append(f"{event_label}：date 日期格式或日期值不合法")
            elif start is not None and event_date < start:
                errors.append(f"{event_label}：date 早于 start_date")
            elif end is not None and event_date > end:
                errors.append(f"{event_label}：date 晚于 end_date")
            if not event.get("title"):
                errors.append(f"{event_label}：缺少 title")
    return errors


def validate_file(path: str | Path = "data/companies.yaml") -> list[str]:
    try:
        return validate_data(load_data(path))
    except (OSError, yaml.YAMLError) as exc:
        return [f"无法读取数据文件：{exc}"]


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    path = args[0] if args else "data/companies.yaml"
    errors = validate_file(path)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    count = len(load_data(path).get("companies", []))
    print(f"OK: {count} 条记录校验通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
