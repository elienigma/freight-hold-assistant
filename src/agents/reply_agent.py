from src.agents.triage import triage_message

from src.services.shipments import ShipmentRepository
from src.services.ownership import verify_ownership
from src.services.hold_analysis import analyze_shipment

from src.retrieval.engine import RetrievalEngine
from src.privacy.gateway import PrivacyGateway
from src.agents.dd_response import DDResponse
from src.agents.document_response import DocumentResponse


class ReplyAgent:

    def __init__(self, repository=None):

        self.repository = (
            repository
            if repository is not None
            else ShipmentRepository()
        )
        self.gateway = PrivacyGateway()
        self.retrieval = None
        self.dd_response = None
        self.document_response = None

    def manual_review(self, reason):

        return {
            "status": "manual_review",
            "reason": reason,
            "job_id": None,
            "question": "Customer inquiry requires review",
            "draft": None,
            "evidence": [],
        }

    def get_retrieval(self):

        if self.retrieval is None:

            engine = RetrievalEngine()
            engine.build()

            self.retrieval = engine

        return self.retrieval

    def process(self, chat_id, message):

        triage = triage_message(
            message,
            self.repository,
        )

        if triage["status"] != "ownership_check_required":

            return self.manual_review(
                triage["reason"]
            )

        job_id = triage["reference"]

        shipment = self.repository.get_shipment(
            job_id
        )

        # Authorization must precede evidence retrieval.

        if not shipment or not verify_ownership(
            str(chat_id), shipment
        ):

            return self.manual_review(
                "Customer authorization not established"
            )

                # D&D investigation after ownership verification

        if triage["intent"] == "dd_calculation":

            try:

                if self.dd_response is None:

                    self.dd_response = DDResponse(
                        repository=self.repository
                    )

                result = self.dd_response.investigate(
                    job_id
                )

                if result["status"] != "answered":

                    return self.manual_review(
                        "Insufficient D&D evidence"
                    )

                evidence = [
                    {
                        "citation": "Internal D&D investigation",
                        "text": self.gateway.mask_text(
                            result["answer"]
                        ),
                        "source_type": "dd_investigation",
                    }
                ]

                for item in result.get("citations", []):

                    evidence.append({
                        "citation": self.gateway.mask_text(
                            str(item["citation"])
                        ),
                        "text": self.gateway.mask_text(
                            str(item["text"])
                        ),
                        "source_type": item["source_type"],
                    })

                return {
                    "status": "manual_review",
                    "reason": (
                        "D&D responsibility requires "
                        "human investigation"
                    ),
                    "job_id": job_id,
                    "question": (
                        "Verified customer D&D inquiry"
                    ),
                    "draft": None,
                    "evidence": evidence,
                }

            except Exception:

                return self.manual_review(
                    "D&D investigation unavailable"
                )

        # Document investigation after ownership verification

        if triage["intent"] == "document_mismatch":

            try:

                if getattr(self, "document_response", None) is None:

                    self.document_response = DocumentResponse(
                        repository=self.repository
                    )

                result = self.document_response.investigate(
                    job_id
                )

                citations = result.get("citations", [])

                if not citations or not result.get("answer"):

                    return self.manual_review(
                        "Insufficient document evidence"
                    )

                evidence = [{
                    "citation": "Internal document investigation",
                    "text": self.gateway.mask_text(
                        result["answer"]
                    ),
                    "source_type": "document_investigation",
                }]

                for item in citations:

                    evidence.append({
                        "citation": self.gateway.mask_text(
                            str(item.get("citation", ""))
                        ),
                        "text": self.gateway.mask_text(
                            str(item.get("text", ""))
                        ),
                        "source_type": self.gateway.mask_text(
                            str(item.get("source_type", ""))
                        ),
                    })

                return {
                    "status": "manual_review",
                    "reason": (
                        "Document findings require "
                        "human verification"
                    ),
                    "job_id": job_id,
                    "question": (
                        "Verified customer document inquiry"
                    ),
                    "draft": None,
                    "evidence": evidence,
                }

            except Exception:

                return self.manual_review(
                    "Document investigation unavailable"
                )

        if triage["intent"] != "shipment_status":

            return self.manual_review(
                "Specialized investigation required"
            )


        analysis = analyze_shipment(shipment)

        findings = analysis.get("findings", [])

        if not findings:

            return self.manual_review(
                "Insufficient shipment evidence"
            )

        evidence = []
        observations = []

        for finding in findings:

            category = str(
                finding.get("category", "")
            ).lower()

            status = str(
                finding.get("status", "")
            ).upper()

            if "permit" in category and status in (
                "PND", "PENDING", "SUB", "HOLD"
            ):

                observation = (
                    "The available permit record "
                    "indicates an unresolved approval."
                )

                source = shipment.get("sources", {}).get(
                    "permits", "SE16_PRMMST.txt"
                )

            elif "customs" in category and status in (
                "SUB", "PND", "PENDING", "HOLD",
                "HLD", "QUERY", "QRY"
            ):

                observation = (
                    "The available customs record "
                    "indicates that clearance is "
                    "not yet confirmed."
                )

                source = shipment.get("sources", {}).get(
                    "customs", "SE16_CUSREF.txt"
                )

            else:

                continue

            if observation not in observations:

                observations.append(observation)

                evidence.append({
                    "citation": source,
                    "text": observation,
                    "source_type": "shipment_record",
                })

        if not observations:

            return self.manual_review(
                "No supported shipment observations"
            )

        query = " ".join(observations)

        retrieval = self.get_retrieval()

        result = retrieval.search(
            query,
            top_k=3,
            method="semantic",
        )

        if result.get("status") != "found":

            return self.manual_review(
                "No matching procedure evidence"
            )

        for item in result.get("results", []):

            if item.get("source_type") != "current_procedure":

                continue

            evidence.append({
                "citation": self.gateway.mask_text(
                    str(item.get("citation", ""))
                ),
                "text": self.gateway.mask_text(
                    str(item.get("text", ""))
                ),
                "source_type": "current_procedure",
            })

        if not any(
            item["source_type"] == "current_procedure"
            for item in evidence
        ):

            return self.manual_review(
                "Procedure evidence unavailable"
            )

        draft = (
            "Thank you for your shipment inquiry.\n\n"
            + "\n".join(observations)
            + "\n\n"
            "These records indicate a possible "
            "contributing issue, but the exact cause "
            "of the shipment delay has not yet been "
            "confirmed. Further investigation is "
            "required before a release date or "
            "additional charges can be confirmed."
        )

        if self.gateway.mask_text(draft) != draft:

            return self.manual_review(
                "Privacy validation failed"
            )

        return {
            "status": "pending_review",
            "reason": "Supporting evidence available",
            "job_id": job_id,
            "question": "Verified customer shipment inquiry",
            "draft": draft,
            "evidence": evidence,
        }
