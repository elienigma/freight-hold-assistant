import re
import json

from collections import Counter
from email import policy
from email.parser import BytesParser

import pymupdf

from src.config import EXPORT_DIR, DATA_DIR
from src.services.shipments import ShipmentRepository


def normalize_reference(value):

    return re.sub(
        r"[^A-Z0-9]",
        "",
        str(value).upper(),
    )


class EvidenceLinker:

    def __init__(self):

        self.repository = ShipmentRepository()
        self.references = {}

        for job_id, job in self.repository.jobs.items():

            values = [
                job_id,
                job["bl_number"],
            ]

            for row in self.repository.containers[job_id]:

                values.append(row["CNTR NO"])

            for value in values:

                reference = normalize_reference(value)

                if len(reference) >= 8:

                    self.references.setdefault(
                        reference, set()
                    ).add(job_id)

    def match(self, text):

        normalized = normalize_reference(text)

        matches = set()

        for reference, job_ids in self.references.items():

            if reference in normalized:

                matches.update(job_ids)

        return sorted(matches)

    def read_email(self, path):

        message = BytesParser(
            policy=policy.default
        ).parsebytes(path.read_bytes())

        subject = str(message.get("Subject", ""))

        body = message.get_body(
            preferencelist=("plain", "html")
        )

        content = body.get_content() if body else ""

        return subject + "\n" + str(content)

    def read_pdf(self, path):

        with pymupdf.open(path) as document:

            return "\n".join(
                page.get_text()
                for page in document
            )

    def build(self):

        records = []
        counts = Counter()

        for path in sorted(EXPORT_DIR.rglob("*")):

            if not path.is_file():
                continue

            suffix = path.suffix.lower()

            if suffix not in (".pdf", ".eml"):
                continue

            relative = path.relative_to(
                EXPORT_DIR
            ).as_posix()

            filename_matches = self.match(path.stem)

            content_matches = []
            extraction_status = "completed"

            try:

                if suffix == ".pdf":

                    text = self.read_pdf(path)

                    if len(text.strip()) < 40:

                        extraction_status = "ocr_required"

                else:

                    text = self.read_email(path)

                content_matches = self.match(text)

            except Exception:

                extraction_status = "failed"

            matches = sorted(
                set(filename_matches)
                | set(content_matches)
            )

            if len(matches) == 1:

                status = "linked"

            elif len(matches) > 1:

                status = "ambiguous"

            else:

                status = "unlinked"

            counts[status] += 1
            counts[extraction_status] += 1

            records.append({
                "source": relative,
                "type": suffix,
                "job_references": matches,
                "filename_matches": filename_matches,
                "content_matches": content_matches,
                "link_status": status,
                "extraction_status": extraction_status,
                "review_required": True,
                "ai_eligible": False,
            })

        target = DATA_DIR / "linked_evidence.json"

        target.write_text(
            json.dumps(records, indent=2),
            encoding="utf-8",
        )

        print("=" * 45)
        print("SHIPMENT EVIDENCE LINKING")
        print("=" * 45)

        print("Documents processed:", len(records))
        print("Linked:", counts["linked"])
        print("Ambiguous:", counts["ambiguous"])
        print("Unlinked:", counts["unlinked"])
        print("OCR required:", counts["ocr_required"])
        print("Extraction failures:", counts["failed"])
        print("AI eligible documents: 0")
        print("External AI requests: NO")

        return records


if __name__ == "__main__":

    EvidenceLinker().build()
