from datetime import datetime, date
from pathlib import Path

import openpyxl

from src.config import EXPORT_DIR


def normalize_cell(value):
    if value is None:
        return None

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, str):
        return value.strip()

    return value


def extract_tracker(path):
    workbook = openpyxl.load_workbook(
        path,
        read_only=True,
        data_only=True,
    )

    sheets = {}

    try:
        for sheet in workbook.worksheets:
            records = []

            for number, row in enumerate(
                sheet.iter_rows(values_only=True),
                start=1,
            ):
                values = [
                    normalize_cell(value)
                    for value in row
                ]

                if all(
                    value is None or value == ""
                    for value in values
                ):
                    continue

                records.append({
                    "sheet": sheet.title,
                    "row_number": number,
                    "values": values,
                })

            sheets[sheet.title] = records

    finally:
        workbook.close()

    return sheets


if __name__ == "__main__":
    path = EXPORT_DIR / "Ops_Tracker.xlsx"
    sheets = extract_tracker(path)

    print("=" * 45)
    print("EXCEL TRACKER EXTRACTION")
    print("=" * 45)

    total = 0

    for name, records in sheets.items():
        print(f"{name}: {len(records)} non-empty rows")
        total += len(records)

    print(f"\nTotal worksheets: {len(sheets)}")
    print(f"Total non-empty rows: {total}")
    print("External AI requests: NO")
