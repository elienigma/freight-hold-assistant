import os
from pathlib import Path
from datetime import date
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]

load_dotenv(ROOT_DIR / ".env")


def resolve_path(value):
    path = Path(value)

    if not path.is_absolute():
        path = ROOT_DIR / path

    return path.resolve()


SOURCE_DIR = resolve_path(
    os.getenv("SOURCE_DIR", "../Capstone2_student")
)

DATA_DIR = resolve_path(
    os.getenv("DATA_DIR", "./data")
)

EXPORT_DIR = SOURCE_DIR / "exports"
COMPANY_DIR = SOURCE_DIR / "company_files"

DATABASE_PATH = resolve_path(
    os.getenv("DATABASE_PATH", "./data/freight.db")
)

SCENARIO_DATE = date.fromisoformat(
    os.getenv("SCENARIO_DATE", "2026-11-20")
)

DATA_DIR.mkdir(parents=True, exist_ok=True)
