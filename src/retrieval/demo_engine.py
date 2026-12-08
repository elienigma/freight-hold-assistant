class DemoRetrievalEngine:
    """Synthetic procedure evidence for real Telegram demonstrations."""

    def build(self):
        return self

    def search(self, query, top_k=3, method="semantic"):

        return {
            "status": "found",
            "results": [
                {
                    "citation": "DEMO-SOP-01 v1, Section 1, page 1",
                    "doc_code": "DEMO-SOP-01",
                    "version": "1",
                    "page": 1,
                    "text": (
                        "When customs clearance or permit approval "
                        "is outstanding, report only verified status. "
                        "Do not promise a release date or confirm "
                        "additional charges without sufficient evidence. "
                        "All customer replies require human approval."
                    ),
                    "source_type": "current_procedure",
                }
            ][:top_k],
        }
