import os
import re
import json

import numpy as np
import pymupdf

from rank_bm25 import BM25Okapi

from src.config import DATA_DIR
from src.retrieval.registry import ProcedureRegistry
from src.privacy.gateway import PrivacyGateway


os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

REVIEW_FILE = DATA_DIR / "approved_procedure_pages.json"


def tokenize(text):

    return re.findall(
        r"[a-z0-9]+",
        text.lower(),
    )


def chunk_text(text, size=160, overlap=30):

    words = text.split()

    if not words:
        return []

    chunks = []

    for start in range(0, len(words), size - overlap):

        chunks.append(
            " ".join(words[start:start + size])
        )

        if start + size >= len(words):
            break

    return chunks


class RetrievalEngine:

    def __init__(self):

        self.registry = ProcedureRegistry()
        self.gateway = PrivacyGateway()

        self.chunks = []
        self.model = None
        self.vectors = None
        self.bm25 = None

    def build(self):

        from sentence_transformers import (
            SentenceTransformer,
        )

        if not REVIEW_FILE.exists():

            raise RuntimeError(
                "Procedure page review is required"
            )

        approvals = json.loads(
            REVIEW_FILE.read_text(encoding="utf-8")
        )

        self.chunks = []

        for record in self.registry.list_current():

            filename = record["file"]

            approved_pages = set(
                approvals.get(filename, [])
            )

            if not approved_pages:
                continue

            path = self.registry.directory / filename

            with pymupdf.open(path) as document:

                for page_number, page in enumerate(
                    document, start=1
                ):

                    if page_number not in approved_pages:
                        continue

                    raw_text = page.get_text().strip()

                    if len(raw_text) < 40:
                        continue

                    masked_text = self.gateway.mask_text(
                        raw_text
                    )

                    # Reject any page that fails validation.
                    self.gateway.prepare_for_ai(
                        masked_text
                    )

                    for index, chunk in enumerate(
                        chunk_text(masked_text), start=1
                    ):

                        self.chunks.append({
                            "doc_code": record["doc_code"],
                            "version": record["version"],
                            "title": record["title"],
                            "file": filename,
                            "page": page_number,
                            "chunk": index,
                            "text": chunk,
                            "source_type": "current_procedure",
                            "citation": (
                                f"{record['doc_code']} "
                                f"v{record['version']}, "
                                f"page {page_number}"
                            ),
                        })

        if not self.chunks:

            raise RuntimeError(
                "No approved procedure content available"
            )

        texts = [
            item["text"] for item in self.chunks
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
            tokenize(text) for text in texts
        ])

        return len(self.chunks)

    def search(self, query, top_k=3, method="semantic"):

        if self.model is None:

            raise RuntimeError(
                "Retrieval index has not been built"
            )

        query = self.gateway.mask_text(
            str(query).strip()
        )

        self.gateway.prepare_for_ai(query)

        if not query:

            return {
                "status": "no_match",
                "results": [],
            }

        if method == "semantic":

            vector = self.model.encode(
                [query],
                normalize_embeddings=True,
                show_progress_bar=False,
            )[0]

            scores = self.vectors @ vector

            # Initial threshold; tune during evaluation.
            threshold = 0.35

        elif method == "keyword":

            scores = self.bm25.get_scores(
                tokenize(query)
            )

            threshold = 0.01

        else:

            raise ValueError(
                "Unsupported retrieval method"
            )

        indexes = np.argsort(scores)[::-1]

        results = []

        for index in indexes:

            score = float(scores[index])

            if score < threshold:
                continue

            result = dict(
                self.chunks[int(index)]
            )

            result["score"] = round(score, 4)

            results.append(result)

            if len(results) >= top_k:
                break

        return {
            "status": (
                "found" if results else "no_match"
            ),
            "method": method,
            "results": results,
        }


if __name__ == "__main__":

    engine = RetrievalEngine()

    count = engine.build()

    print("=" * 45)
    print("LOCAL RAG RETRIEVAL ENGINE")
    print("=" * 45)

    print("Indexed chunks:", count)
    print("Embedding dimensions:", engine.vectors.shape[1])

    questions = [
        "What should we do when an import permit is pending?",
        "What happens when a vessel misses its cut-off?",
        "How should document mismatches be handled?",
        "Who is responsible for demurrage charges?",
    ]

    for question in questions:

        print("\nQUESTION:", question)

        for method in ("semantic", "keyword"):

            result = engine.search(
                question,
                top_k=3,
                method=method,
            )

            print(method.upper())

            for item in result["results"]:

                print(
                    item["citation"],
                    "Score:", item["score"],
                )

    print("\nExternal AI requests: NO")
