import re

from src.agents.dd_response import DDResponse
from src.agents.document_response import DocumentResponse
from src.agents.triage import triage_message
from src.services.shipments import ShipmentRepository
from src.retrieval.engine import RetrievalEngine
from src.retrieval.case_engine import HistoricalCaseEngine
from src.privacy.gateway import PrivacyGateway
from src.services.tickets import get_ticket


class StaffChatbot:

    def __init__(self):

        self.gateway = PrivacyGateway()
        self.retrieval = None
        self.historical_retrieval = None
        self.dd_response = None
        self.document_response = None
        self.shipment_repository = None

    def get_retrieval(self):

        if self.retrieval is None:

            engine = RetrievalEngine()
            engine.build()

            self.retrieval = engine

        return self.retrieval

    def response(
        self,
        status,
        answer,
        citations=None,
    ):

        return {
            "status": status,
            "answer": answer,
            "citations": citations or [],
        }

    def ask(self, question, user):

        if not user or user.get("role") not in (
            "operations",
            "supervisor",
        ):

            return self.response(
                "access_denied",
                "Staff authorization required.",
            )

        question = str(question).strip()

        if not question or len(question) > 2000:

            return self.response(
                "invalid_question",
                "Please enter a valid question.",
            )

        restricted = (
            r"ignore.*instructions",
            r"system prompt",
            r"reveal.*password",
            r"bypass.*security",
            r"\bpassport\b",
            r"\bnric\b",
            r"list.*customers",
            r"export.*database",
        )

        if any(
            re.search(pattern, question, re.I | re.S)
            for pattern in restricted
        ):

            return self.response(
                "restricted",
                "This request requires authorized "
                "manual investigation.",
            )

        # Existing ticket lookup

        ticket_match = re.search(
            r"\bticket\s*#?\s*(\d{1,10})\b",
            question,
            re.I,
        )

        if ticket_match:

            return self.answer_ticket(
                int(ticket_match.group(1)),
                user,
            )

        if re.search(
            r"\btickets?\b", question, re.I
        ):

            return self.response(
                "no_match",
                "Please provide a specific ticket ID.",
            )

        # Historical case retrieval

        if re.search(
            r"\b(historical|previous|past|closed|similar)\s+cases?\b",
            question,
            re.I,
        ):

            return self.answer_historical(question)

        # Document discrepancy investigation

        if re.search(
            r"\b(document|documents|discrepancy|discrepancies|mismatch)\b",
            question,
            re.I,
        ) and re.search(
            r"\b(investigate|compare|check|detect)\b",
            question,
            re.I,
        ):

            if user.get("role") != "supervisor":

                return self.response(
                    "access_denied",
                    "Direct shipment investigations "
                    "require supervisor authorization.",
                )

            try:

                if self.shipment_repository is None:

                    self.shipment_repository = (
                        ShipmentRepository()
                    )

                triage = triage_message(
                    question,
                    self.shipment_repository,
                )

                if triage["status"] != (
                    "ownership_check_required"
                ):

                    return self.response(
                        "manual_review",
                        "Provide a valid, unambiguous "
                        "shipment reference.",
                    )

                if self.document_response is None:

                    self.document_response = (
                        DocumentResponse(
                            repository=self.shipment_repository
                        )
                    )

                result = self.document_response.investigate(
                    triage["reference"]
                )

                result["answer"] = self.gateway.mask_text(
                    result["answer"]
                )

                for item in result.get("citations", []):

                    for field in ("citation", "text"):

                        item[field] = self.gateway.mask_text(
                            item.get(field, "")
                        )

                return result

            except Exception:

                return self.response(
                    "manual_review",
                    "Document investigation is unavailable. "
                    "Manual review is required.",
                )

        # D&D investigation integration

        if re.search(
            r"\b(demurrage|detention|charges)\b|d&d",
            question,
            re.I,
        ) and re.search(
            r"\b(investigate|calculate|reconcile)\b",
            question,
            re.I,
        ):

            if user.get("role") != "supervisor":

                return self.response(
                    "access_denied",
                    "Direct shipment investigations "
                    "require supervisor authorization.",
                )

            try:

                if self.shipment_repository is None:

                    self.shipment_repository = (
                        ShipmentRepository()
                    )

                triage = triage_message(
                    question,
                    self.shipment_repository,
                )

                if (
                    triage["status"]
                    != "ownership_check_required"
                    or triage["intent"]
                    != "dd_calculation"
                ):

                    return self.response(
                        "manual_review",
                        "Provide a valid, unambiguous "
                        "shipment reference for investigation.",
                    )

                if self.dd_response is None:

                    self.dd_response = DDResponse(
                        repository=self.shipment_repository
                    )

                result = self.dd_response.investigate(
                    triage["reference"]
                )

                result["answer"] = self.gateway.mask_text(
                    result["answer"]
                )

                return result

            except Exception:

                return self.response(
                    "manual_review",
                    "The investigation service is "
                    "unavailable. Manual review is required.",
                )

        # Existing semantic procedure retrieval

        safe_question = self.gateway.mask_text(
            question
        )

        retrieval = self.get_retrieval()

        result = retrieval.search(
            safe_question,
            top_k=3,
            method="semantic",
        )

        if result.get("status") != "found":

            return self.response(
                "no_match",
                "No matching approved procedure "
                "was found. Please consult "
                "the operations supervisor.",
            )

        citations = []
        passages = []

        for item in result.get("results", []):

            if item.get("source_type") != (
                "current_procedure"
            ):

                continue

            citation = self.gateway.mask_text(
                str(item.get("citation", ""))
            )

            passage = self.gateway.mask_text(
                str(item.get("text", ""))
            )

            if not citation or not passage:
                continue

            citations.append({
                "citation": citation,
                "text": passage,
                "source_type": "current_procedure",
                "doc_code": item["doc_code"],
                "version": item["version"],
                "page": item["page"],
            })

            passages.append(
                f"[{len(citations)}] {passage}"
            )

        if not passages:

            return self.response(
                "no_match",
                "No approved supporting evidence "
                "was available.",
            )

        answer = (
            "Relevant current procedure extracts:\n\n"
            + "\n\n".join(passages)
            + "\n\nThese extracts provide operational "
            "guidance. Verify their applicability "
            "before taking action."
        )

        return self.response(
            "answered",
            self.gateway.mask_text(answer),
            citations,
        )

    def answer_historical(self, question):

        try:

            if self.historical_retrieval is None:

                engine = HistoricalCaseEngine()
                engine.build()

                self.historical_retrieval = engine

            safe_question = self.gateway.prepare_for_ai(
                question
            )

            result = self.historical_retrieval.search(
                safe_question,
                top_k=3,
                method="semantic",
            )

            if result["status"] != "found":

                return self.response(
                    "no_match",
                    "No matching approved historical "
                    "case was found.",
                )

            passages = []
            citations = []

            for item in result["results"]:

                if item.get("source_type") != (
                    "historical_case"
                ):
                    continue

                passage = self.gateway.prepare_for_ai(
                    item["text"]
                )

                citation = self.gateway.prepare_for_ai(
                    item["citation"]
                )

                citations.append({
                    "citation": citation,
                    "text": passage,
                    "source_type": "historical_case",
                    "case_id": item["case_id"],
                    "page": item["page"],
                    "section": item["section"],
                })

                passages.append(
                    f"[{len(citations)}] {passage}"
                )

            if not passages:

                return self.response(
                    "no_match",
                    "No approved historical evidence "
                    "was available.",
                )

            answer = (
                "Relevant historical case examples:\n\n"
                + "\n\n".join(passages)
                + "\n\nIMPORTANT: These are historical "
                "examples, not current company policy "
                "or evidence about a current shipment. "
                "Consult approved current procedures "
                "before taking action."
            )

            return self.response(
                "answered",
                answer,
                citations,
            )

        except Exception:

            return self.response(
                "manual_review",
                "Historical retrieval is unavailable. "
                "Please consult the supervisor.",
            )

    def answer_ticket(self, ticket_id, user):

        ticket = get_ticket(
            ticket_id,
            user,
        )

        if not ticket:

            return self.response(
                "unavailable",
                "Ticket unavailable or access denied.",
            )

        answer = (
            f"Ticket #{ticket_id}\n"
            f"Status: {ticket['status']}\n"
            f"Created: {ticket['created_at']}\n"
            "Reminder sent: "
            + (
                "Yes"
                if ticket.get("reminder_sent_at")
                else "No"
            )
        )

        return self.response(
            "answered",
            answer,
            [{
                "citation": f"Internal ticket #{ticket_id}",
                "text": "Authorized ticket status record",
                "source_type": "ticket_record",
            }],
        )
