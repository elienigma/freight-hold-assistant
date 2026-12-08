import pytest

from src.ingestion.legacy import (
    normalize_container,
    normalize_date,
    normalize_amount,
    parse_jobs,
    parse_report,
    load_legacy,
)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("ABCU 123456 7", "ABCU1234567"),
        ("ABCU-1234567", "ABCU1234567"),
        ("abcu1234567", "ABCU1234567"),
    ],
)
def test_container(raw, expected):
    assert normalize_container(raw) == expected


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("20.11.2026", "2026-11-20"),
        ("20.11.26", "2026-11-20"),
        ("2026-11-20", "2026-11-20"),
        ("", None),
    ],
)
def test_date(raw, expected):
    assert normalize_date(raw) == expected


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("720,00", "720.00"),
        ("1.320,00", "1320.00"),
        ("150,00-", "-150.00"),
        ("100.50", "100.50"),
    ],
)
def test_amount(raw, expected):
    assert normalize_amount(raw) == expected


def test_invalid_date():
    with pytest.raises(ValueError):
        normalize_date("invalid")


def test_job_parser(tmp_path):
    path = tmp_path / "jobs.txt"

    path.write_text(
        "PAGE 001\n"
        "IM260999 I Synthetic Company "
        "TESTBL123 TEST VESSEL "
        "20.11.2026 HLD\n"
        "TOTAL: 1\n",
        encoding="utf-8",
    )

    rows = parse_jobs(path)

    assert len(rows) == 1
    assert rows[0]["job_id"] == "IM260999"
    assert rows[0]["bl_number"] == "TESTBL123"
    assert rows[0]["direction"] == "import"
    assert rows[0]["status"] == "HLD"


def test_repeated_headers(tmp_path):
    path = tmp_path / "report.csv"

    path.write_text(
        "JOB;STATUS\n"
        "IM260999;HLD\n"
        "SUBTOTAL;1\n"
        "JOB;STATUS\n"
        "EX260999;QRY\n",
        encoding="utf-8",
    )

    rows = parse_report(path, "JOB;STATUS")

    assert len(rows) == 2


def test_cp1252(tmp_path):
    path = tmp_path / "report.csv"

    path.write_bytes(
        "JOB;DESCRIPTION\n"
        "IM260999;Café shipment\n".encode("cp1252")
    )

    rows = parse_report(
        path,
        "JOB;DESCRIPTION",
    )

    assert rows[0]["DESCRIPTION"] == "Café shipment"




