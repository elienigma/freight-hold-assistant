import json

from collections import Counter, defaultdict
from pathlib import Path

from src.config import DATA_DIR, EXPORT_DIR
from src.services.shipments import ShipmentRepository

from src.ingestion.document_fields import (
    extract_native_document,
)

from src.services.document_comparison import (
    compare_shipment_documents,
)


from src.ingestion.ocr_fields import extract_ocr_document
from src.ingestion.evidence_linker import EvidenceLinker


class DocumentInvestigator:

    def __init__(self, repository=None):

        self.repository = (
            repository or ShipmentRepository()
        )

        self.index = defaultdict(list)
        self.ocr_linker = None

        index_file = DATA_DIR / "linked_evidence.json"

        records = json.loads(
            index_file.read_text(encoding="utf-8")
        )

        for record in records:

            if record.get("link_status") != "linked":
                continue

            references = record.get(
                "job_references", []
            )

            if len(references) != 1:
                continue

            self.index[references[0]].append(record)

    def investigate(self, reference):

        matches = self.repository.find_jobs(reference)

        if len(matches) != 1:

            return {
                "status": "manual_review",
                "reason": "Missing or ambiguous reference",
                "customer_reply_allowed": False,
            }

        job_id = matches[0]

        documents = []
        ocr_documents = []
        skipped = Counter()

        allowed_prefixes = {
            "BL", "INV", "PL", "K1", "K2",
        }

        root = EXPORT_DIR.resolve()

        for record in self.index.get(job_id, []):

            path = (
                EXPORT_DIR / record["source"]
            ).resolve()

            if not path.is_relative_to(root):

                skipped["unsafe_path"] += 1
                continue

            if path.suffix.lower() != ".pdf":
                continue

            if record.get("extraction_status") == "ocr_required":

                if record.get("ocr_status") not in (
                    "completed", "linked"
                ):
                    skipped["ocr_unavailable"] += 1
                    continue

                try:

                    if self.ocr_linker is None:
                        self.ocr_linker = EvidenceLinker()

                    extracted = extract_ocr_document(
                        path,
                        record,
                        self.ocr_linker.match,
                        job_id,
                    )

                    if not extracted:
                        skipped["ocr_no_usable_fields"] += 1

                    ocr_documents.extend(extracted)

                except Exception:

                    skipped["ocr_extraction_failed"] += 1

                continue

            prefix = path.stem.split("_")[0].upper()

            if prefix not in allowed_prefixes:

                skipped["unsupported_document"] += 1
                continue

            if not path.is_file():

                skipped["missing_file"] += 1
                continue

            try:

                extracted = extract_native_document(path)

                for item in extracted:

                    item["source"] = str(
                        path.relative_to(root)
                    )

                    documents.append(item)

            except Exception:

                skipped["extraction_failed"] += 1

        result = compare_shipment_documents(
            documents
        )

        result["job_id"] = job_id

        result["native_documents"] = len(documents)
        result["ocr_documents"] = len(ocr_documents)

        ocr_comparison = compare_shipment_documents(
            documents + ocr_documents
        )

        ocr_sources = {
            item["source"] for item in ocr_documents
        }

        result["ocr_candidate_discrepancies"] = [
            item
            for item in ocr_comparison["discrepancies"]
            if item["source_a"] in ocr_sources
            or item["source_b"] in ocr_sources
        ]

        result["ocr_review_observations"] = [
            item
            for item in ocr_comparison["observations"]
            if item["source_a"] in ocr_sources
            or item["source_b"] in ocr_sources
        ]

        for item in result["ocr_candidate_discrepancies"]:
            item["verified"] = False
            item["review_required"] = True
            item["extraction_method"] = "local_ocr"

        result["ocr_human_verification_required"] = True

        result["document_types"] = dict(
            Counter(
                item["document_type"]
                for item in documents
            )
        )

        result["skipped_documents"] = dict(skipped)

        result["association_verified"] = False

        result["limitations"] = [
            "Document links are candidate associations.",
            "OCR-derived findings require visual verification.",
            "Document versions and authenticity "
            "require human verification.",
            "Candidate discrepancies do not establish "
            "financial responsibility.",
        ]

        return result


if __name__ == "__main__":

    investigator = DocumentInvestigator()

    counts = Counter()
    fields = Counter()
    skipped = Counter()

    for job_id in investigator.repository.jobs:

        result = investigator.investigate(job_id)

        counts["shipments_analyzed"] += 1

        counts["ocr_documents"] += result.get(
            "ocr_documents", 0
        )

        counts["ocr_candidate_discrepancies"] += len(
            result.get("ocr_candidate_discrepancies", [])
        )

        counts["ocr_review_observations"] += len(
            result.get("ocr_review_observations", [])
        )

        counts[result["status"]] += 1

        counts["documents_compared"] += result.get(
            "documents_compared", 0
        )

        counts["field_comparisons"] += result.get(
            "comparison_count", 0
        )

        counts["candidate_discrepancies"] += len(
            result.get("discrepancies", [])
        )

        counts["review_observations"] += len(
            result.get("observations", [])
        )

        for item in result.get("discrepancies", []):

            fields[item["field"]] += 1

        skipped.update(
            result.get("skipped_documents", {})
        )

    print("DOCUMENT DISCREPANCY INVESTIGATION")

    for key, value in sorted(counts.items()):

        print(f"{key}: {value}")

    print("\nCandidate discrepancies by field:")

    for key, value in sorted(fields.items()):

        print(f"{key}: {value}")

    print("\nSkipped documents:")

    for key, value in sorted(skipped.items()):

        print(f"{key}: {value}")

    print("\nRaw field values exported: NO")
    print("External AI requests: NO")
    print("Customer delivery authorized: NO")
