import csv
import re

from datetime import datetime
from decimal import Decimal
from pathlib import Path

from src.config import EXPORT_DIR


JOB_PATTERN = re.compile(r"^(?:IM|EX)\d{6}$")


def read_legacy(path):
    raw = Path(path).read_bytes()

    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


def normalize_container(value):
    return re.sub(
        r"[^A-Z0-9]", "", str(value).upper()
    )


def normalize_date(value):
    value = str(value or "").strip()

    if not value:
        return None

    for fmt in (
        "%d.%m.%Y",
        "%d.%m.%y",
        "%Y-%m-%d",
    ):
        try:
            return datetime.strptime(
                value, fmt
            ).date().isoformat()
        except ValueError:
            continue

    raise ValueError("Unsupported date format")


def normalize_amount(value):
    value = str(value).strip()

    if not value:
        return None

    negative = value.endswith("-")

    if negative:
        value = value[:-1].strip()

    if "," in value:
        value = value.replace(".", "")
        value = value.replace(",", ".")

    amount = Decimal(value)

    if negative:
        amount = -abs(amount)

    return str(amount)


def parse_jobs(path):
    records = []

    pattern = re.compile(
        r"^(?P<job_id>(?:IM|EX)\d{6})\s+"
        r"(?P<direction>[IE])\s+"
        r"(?P<customer>.+?)\s+"
        r"(?P<bl_number>[A-Z]+\d+)\s+"
        r"(?P<vessel>.+?)\s+"
        r"(?P<date>\d{2}\.\d{2}\.\d{4})\s+"
        r"(?P<status>[A-Z]+)$"
    )

    for line_number, line in enumerate(
        read_legacy(path).splitlines(), start=1
    ):
        line = line.strip()

        if not re.match(r"^(IM|EX)\d{6}\b", line):
            continue

        match = pattern.fullmatch(line)

        if not match:
            raise ValueError(
                f"Unrecognized job record layout "
                f"at line {line_number}"
            )

        record = match.groupdict()

        record["customer"] = record["customer"].strip()
        record["vessel"] = record["vessel"].strip()

        record["date"] = normalize_date(
            record["date"]
        )

        record["direction"] = (
            "import"
            if record["direction"] == "I"
            else "export"
        )

        records.append(record)

    if not records:
        raise ValueError("No shipment jobs found")

    return records


def parse_report(path, header, delimiter=";"):
    lines = read_legacy(path).splitlines()

    header_fields = header.split(delimiter)
    records = []
    found_header = False

    for line_number, line in enumerate(lines, start=1):
        fields = next(
            csv.reader([line], delimiter=delimiter)
        )

        fields = [field.strip() for field in fields]

        if fields == header_fields:
            found_header = True
            continue

        if not found_header or not fields:
            continue

        if not JOB_PATTERN.fullmatch(fields[0]):
            continue

        if len(fields) != len(header_fields):
            raise ValueError(
                f"Invalid legacy report column count "
                f"at line {line_number}"
            )

        records.append(
            dict(zip(header_fields, fields))
        )

    if not found_header:
        raise ValueError(
            f"Report header not found: {Path(path).name}"
        )

    return records


def parse_containers(path):
    records = parse_report(
        path,
        "JOB;CNTR NO;SZ;TY;SEAL;DISCH;"
        "GATE OUT;GATE IN;EMPTY RTN",
    )

    for record in records:
        record["CNTR NO"] = normalize_container(
            record["CNTR NO"]
        )

        for field in (
            "DISCH",
            "GATE OUT",
            "GATE IN",
            "EMPTY RTN",
        ):
            record[field] = normalize_date(
                record[field]
            )

    return records


def parse_charges(path):
    records = parse_report(
        path,
        "JOB;LN;CODE;DESCRIPTION;CUR;"
        "AMOUNT;RATE;INVOICE;POSTED",
    )

    for record in records:
        record["AMOUNT"] = normalize_amount(
            record["AMOUNT"]
        )

        record["POSTED"] = normalize_date(
            record["POSTED"]
        )

    return records


def parse_customs(path):
    return parse_report(
        path,
        "JOBNO\tFORMTYPE\tFORMNO\tSUBMITDT\t"
        "CUSSTATUS\tAPPRDT\tHSCODE\tCIFMYR\tDUTYMYR",
        delimiter="\t",
    )


def parse_permits(path):
    return parse_report(
        path,
        "JOBNO\tPRMTYPE\tPRMNO\tAPPLDT\t"
        "APPRDT\tSTATUS",
        delimiter="\t",
    )


def parse_party_master(path):
    lines = read_legacy(path).splitlines()

    for index, line in enumerate(lines):
        if line.startswith("PARTYID\t"):
            return list(
                csv.DictReader(
                    lines[index:],
                    delimiter="\t",
                )
            )

    raise ValueError("Party master header missing")


def load_legacy():
    return {
        "jobs": parse_jobs(
            EXPORT_DIR / "LEGACY_JOB_LIST.txt"
        ),
        "containers": parse_containers(
            EXPORT_DIR / "LEGACY_CONTAINER_LIST.csv"
        ),
        "charges": parse_charges(
            EXPORT_DIR / "LEGACY_CHARGES.csv"
        ),
        "customs": parse_customs(
            EXPORT_DIR / "SE16_CUSREF.txt"
        ),
        "permits": parse_permits(
            EXPORT_DIR / "SE16_PRMMST.txt"
        ),
    }


if __name__ == "__main__":
    records = load_legacy()

    print("=" * 45)
    print("LEGACY NORMALIZATION REPORT")
    print("=" * 45)

    for category, rows in records.items():
        print(f"{category}: {len(rows)} records")

    print("Legacy database accessed: NO")
    print("External AI requests: NO")
