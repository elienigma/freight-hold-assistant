import json
import pymupdf

from src.config import DATA_DIR
from src.retrieval.registry import ProcedureRegistry


REVIEW_FILE = DATA_DIR / "approved_procedure_pages.json"


def main():

    registry = ProcedureRegistry()

    approvals = {}

    if REVIEW_FILE.exists():

        approvals = json.loads(
            REVIEW_FILE.read_text(encoding="utf-8")
        )

    for record in registry.list_current():

        filename = record["file"]

        if filename in approvals:
            continue

        path = registry.directory / filename

        approved = []

        with pymupdf.open(path) as document:

            print("\nDOCUMENT:", record["doc_code"])
            print("Title:", record["title"])
            print("Pages:", len(document))

            for number, page in enumerate(
                document, start=1
            ):

                text = page.get_text().strip()

                print("\n" + "=" * 45)
                print("PAGE:", number)
                print(text)

                if len(text) < 40:

                    print("Skipped: OCR review required")
                    continue

                answer = input(
                    "\nSafe for local indexing? [y/n]: "
                ).strip().lower()

                if answer == "y":
                    approved.append(number)

        approvals[filename] = approved

        REVIEW_FILE.write_text(
            json.dumps(approvals, indent=2),
            encoding="utf-8",
        )

    print("\nProcedure review completed.")

    print(
        "Approved pages:",
        sum(len(pages) for pages in approvals.values()),
    )


if __name__ == "__main__":
    main()
