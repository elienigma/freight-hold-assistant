import numpy as np
import re

from src.retrieval.case_registry import CaseRegistry

from rank_bm25 import BM25Okapi

from src.retrieval.engine import (
    RetrievalEngine,
    MODEL_NAME,
    tokenize,
)

from src.retrieval.case_safety import (
    load_safe_passages,
)

from src.privacy.gateway import PrivacyGateway


class HistoricalCaseEngine(RetrievalEngine):

    def __init__(self):

        self.gateway = PrivacyGateway()

        self.chunks = []
        self.model = None
        self.vectors = None
        self.bm25 = None

    def build(self):

        from sentence_transformers import (
            SentenceTransformer,
        )

        passages, excluded = load_safe_passages()

        if not passages:

            raise RuntimeError(
                "No approved safe historical passages"
            )

        registry = CaseRegistry()

        directions = {
            item["case_id"]: item["direction"].upper()
            for item in registry.list_cases()
        }

        self.chunks = [
            {
                **item,
                "direction": directions.get(
                    item["case_id"], "UNKNOWN"
                ),
            }
            for item in passages
        ]

        texts = [
            self.gateway.prepare_for_ai(
                item["text"]
            )
            for item in passages
        ]

        self.model = SentenceTransformer(
            MODEL_NAME,
            local_files_only=True,
            device="cpu",
        )

        self.vectors = self.model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        self.bm25 = BM25Okapi([
            tokenize(text)
            for text in texts
        ])

        return len(self.chunks)

    def search(
        self,
        query,
        top_k=3,
        method="semantic",
    ):

        if not 1 <= top_k <= 10:

            raise ValueError(
                "Invalid retrieval limit"
            )

        result = super().search(
            query,
            top_k=len(self.chunks),
            method=method,
        )

        import_requested = bool(
            re.search(r"\bimport\b", query, re.I)
        )

        export_requested = bool(
            re.search(r"\bexport\b", query, re.I)
        )

        required_direction = None

        if import_requested and not export_requested:
            required_direction = "IMPORT"

        elif export_requested and not import_requested:
            required_direction = "EXPORT"

        selected = []
        seen_text = set()
        seen_cases = set()

        for item in result["results"]:

            if item["source_type"] != "historical_case":
                continue

            if (
                required_direction
                and item.get("direction") != required_direction
            ):
                continue

            if item["text"] in seen_text:
                continue

            if item["case_id"] in seen_cases:
                continue

            seen_text.add(item["text"])
            seen_cases.add(item["case_id"])

            selected.append(item)

            if len(selected) >= top_k:
                break

        return {
            "status": (
                "found" if selected else "no_match"
            ),
            "method": method,
            "results": selected,
            "authoritative_policy": False,
            "current_shipment_evidence": False,
            "warning": (
                "Historical examples only. "
                "Verify current procedures before "
                "taking operational action."
            ),
        }


if __name__ == "__main__":

    engine = HistoricalCaseEngine()

    count = engine.build()

    print("=" * 45)
    print("HISTORICAL CASE RAG")
    print("=" * 45)

    print("Indexed passages:", count)

    print(
        "Embedding dimensions:",
        engine.vectors.shape[1],
    )

    questions = [
        "Shipping documents submitted after vessel cut-off",
        "Import permit approval delayed",
        "Invoice and packing list quantity mismatch",
        "Terminal congestion and unavailable gate slots",
        "Duty payment not received from customer",
        "How to grow vegetables on Mars",
    ]

    for question in questions:

        print("\nQUESTION:", question)

        for method in (
            "semantic",
            "keyword",
        ):

            result = engine.search(
                question,
                top_k=3,
                method=method,
            )

            print(
                method.upper(),
                result["status"],
            )

            for item in result["results"]:

                print(
                    item["citation"],
                    "Score:", item["score"],
                )

    print("\nHistorical policy authority: NO")
    print("Current shipment evidence: NO")
    print("External AI requests: NO")
