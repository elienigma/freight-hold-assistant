from src.services.document_investigation import (
    DocumentInvestigator,
)


class DocumentResponse:

    def __init__(self, repository=None):

        self.service = DocumentInvestigator(
            repository=repository
        )

    def investigate(self, reference):

        result = self.service.investigate(reference)

        if "job_id" not in result:

            return {
                "status": "manual_review",
                "answer": (
                    "A valid and unambiguous shipment "
                    "reference is required."
                ),
                "citations": [],
            }

        native = result.get("discrepancies", [])

        ocr = result.get(
            "ocr_candidate_discrepancies", []
        )

        observations = result.get(
            "observations", []
        )

        ocr_observations = result.get(
            "ocr_review_observations", []
        )

        lines = [
            "DOCUMENT DISCREPANCY INVESTIGATION",
            "",
            f"Shipment: {result['job_id']}",
            (
                "Native documents examined: "
                f"{result.get('native_documents', 0)}"
            ),
            (
                "OCR document pages examined: "
                f"{result.get('ocr_documents', 0)}"
            ),
            (
                "Native candidate discrepancies: "
                f"{len(native)}"
            ),
            (
                "OCR candidate discrepancies: "
                f"{len(ocr)}"
            ),
            (
                "Additional review observations: "
                f"{len(observations) + len(ocr_observations)}"
            ),
            "",
        ]

        citations = []

        for label, findings in (
            ("Native evidence", native),
            ("OCR evidence", ocr),
        ):

            for item in findings:

                field = item["field"]

                detail = (
                    f"{label}: candidate {field} mismatch"
                )

                difference = item.get(
                    "difference_percent"
                )

                if difference is not None:

                    detail += (
                        f" ({difference}% difference)"
                    )

                lines.append(detail)

                citations.append({
                    "citation": (
                        f"{item['type_a']} page "
                        f"{item.get('page_a', 1)} "
                        "compared with "
                        f"{item['type_b']} page "
                        f"{item.get('page_b', 1)}"
                    ),
                    "text": detail,
                    "source_type": "document_comparison",
                })

        if not native and not ocr:

            lines.append(
                "No candidate discrepancy was detected "
                "in the comparable fields."
            )

            lines.append(
                "This does not establish complete "
                "document consistency."
            )

        for missing in result.get(
            "missing_evidence", []
        ):

            lines.append(
                f"Missing evidence: {missing}"
            )

        lines.extend([
            "",
            "OCR findings require visual verification.",
            "Document associations remain unverified.",
            "Financial responsibility is not established.",
            "Human review is required.",
            "Customer delivery is not authorized.",
        ])

        citations.append({
            "citation": "SOP-IMP-07 v3, page 1",
            "text": (
                "Document discrepancy comparison "
                "and tolerance policy."
            ),
            "source_type": "current_procedure",
            "doc_code": "SOP-IMP-07",
            "version": "3",
            "page": 1,
        })

        return {
            "status": "manual_review",
            "answer": "\n".join(lines),
            "citations": citations,
        }
