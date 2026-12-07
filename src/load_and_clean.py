"""Phase 1: Load and clean all sheets from Data/movie_buddy_starter_3000.xlsx."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any

import openpyxl

ROOT_DIR = Path(__file__).resolve().parent.parent
SOURCE_XLSX = ROOT_DIR / "Data" / "movie_buddy_starter_3000.xlsx"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"


def _clean_value(val: Any) -> Any:
    """Normalize cell values: strip strings, convert dates to ISO strings."""
    if isinstance(val, (datetime, date)):
        return val.isoformat()[:10]
    if isinstance(val, str):
        stripped = val.strip()
        return stripped if stripped != "" else None
    return val


def _to_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().upper() == "TRUE"
    return bool(val)


def _sheet_to_dicts(ws) -> list[dict[str, Any]]:
    rows = ws.iter_rows(values_only=True)
    headers = next(rows, None)
    if not headers:
        return []
    clean_headers = [str(h).strip() for h in headers]
    records: list[dict[str, Any]] = []
    for row in rows:
        if not any(cell is not None and str(cell).strip() != "" for cell in row):
            continue
        record = {
            clean_headers[i]: _clean_value(row[i] if i < len(row) else None)
            for i in range(len(clean_headers))
        }
        records.append(record)
    return records


def load_and_clean(
    xlsx_path: Path = SOURCE_XLSX,
    output_dir: Path = PROCESSED_DIR,
) -> dict[str, list[dict[str, Any]]]:
    """Load all sheets, apply Data dictionary cleaning rules, and save to data/processed."""
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)

    titles = _sheet_to_dicts(wb["Titles"])
    where_to_watch = _sheet_to_dicts(wb["Where to watch"])
    data_dictionary = _sheet_to_dicts(wb["Data dictionary"])
    sources_and_credits = _sheet_to_dicts(wb["Sources and credits"])
    wb.close()

    # Clean Where to watch and group by title_id using platform_group
    wtw_by_title: dict[str, list[dict[str, Any]]] = defaultdict(list)
    cleaned_wtw: list[dict[str, Any]] = []
    for row in where_to_watch:
        platform_name = row.get("platform_group") or row.get("platform") or "Unknown"
        entry = {
            "title_id": row.get("title_id"),
            "title": row.get("title"),
            "platform_group": platform_name,
            "platform": row.get("platform"),
            "access_type": row.get("access_type") or "Unknown",
            "region": row.get("region") or "IN",
            "as_of": row.get("as_of"),
        }
        cleaned_wtw.append(entry)
        if entry["title_id"]:
            wtw_by_title[entry["title_id"]].append(
                {
                    "platform_group": entry["platform_group"],
                    "access_type": entry["access_type"],
                    "region": entry["region"],
                    "as_of": entry["as_of"],
                }
            )

    # Clean Titles per Data dictionary rules
    cleaned_titles: list[dict[str, Any]] = []
    for row in titles:
        cert = row.get("certification_in")
        row["certification_in"] = cert if cert else "Unknown"
        row["free_to_watch"] = _to_bool(row.get("free_to_watch"))
        row["has_plot"] = _to_bool(row.get("has_plot"))
        row["where_to_watch"] = wtw_by_title.get(row.get("title_id") or "", [])
        cleaned_titles.append(row)

    output_dir.mkdir(parents=True, exist_ok=True)
    datasets = {
        "titles_cleaned": cleaned_titles,
        "where_to_watch_cleaned": cleaned_wtw,
        "data_dictionary": data_dictionary,
        "sources_and_credits": sources_and_credits,
    }
    for name, data in datasets.items():
        with (output_dir / f"{name}.json").open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    return datasets


if __name__ == "__main__":
    result = load_and_clean()
    for name, rows in result.items():
        print(f"{name}: {len(rows)} rows")
    print("\nSample cleaned titles (first 3):")
    for sample in result["titles_cleaned"][:3]:
        summary = {
            "title_id": sample["title_id"],
            "type": sample["type"],
            "title": sample["title"],
            "language": sample["language"],
            "release_year": sample["release_year"],
            "certification_in": sample["certification_in"],
            "free_to_watch": sample["free_to_watch"],
            "where_to_watch": sample["where_to_watch"][:2],
        }
        print(json.dumps(summary, ensure_ascii=False))
