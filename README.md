# Freight Hold Assistant

## Capstone Project 2

**Developer:** ELI EDWIN

**Case Study:** Selat Bestari Logistics Sdn Bhd

## One-minute demonstration

![Recorded browser demonstration of a synthetic shipment inquiry, staff review, approval and delivery](docs/demo/walkthrough.gif)

[Play the one-minute MP4](https://github.com/elienigma/freight-hold-assistant/raw/refs/heads/main/docs/demo/walkthrough.mp4) ? [Open the screenshot evidence and verification notes](docs/demo/evidence.md)

Follow ticket #1 from a customer question to an approved reply. The recording shows the running staff dashboard, ticket editor, chatbot and approved source viewer. A local test console stands in for Telegram and the reviewer mailbox. Ticket #2 shows what an unlinked sender can learn about the same shipment.

## 1. Project Overview

Freight Hold Assistant is an AI-assisted logistics
investigation and customer communication prototype.

The system consolidates fragmented shipment records,
customs information, carrier tariffs, operational
documents and company procedures into a centralized
investigation and decision-support workflow.

It assists logistics personnel in investigating
shipment delays, calculating demurrage and detention
charges, identifying document discrepancies and
preparing evidence-grounded customer responses.

Customer responses require human approval before
delivery through Telegram.

## 2. Key Features

- Shipment search by job, container or bill of lading.
- Legacy CSV, TXT and Excel data ingestion.
- Native PDF and email extraction.
- Local OCR for scanned documents.
- Document-to-shipment evidence linking.
- Document discrepancy detection.
- Deterministic demurrage and detention calculations.
- Delay responsibility investigation.
- Semantic procedure retrieval.
- Historical case retrieval.
- BM25 keyword retrieval baseline.
- Role-based staff dashboard.
- Customer ownership verification.
- Telegram customer communication.
- Human-in-the-loop approval.
- Persistent email review reminders.
- Audit logging and duplicate delivery prevention.
- Personal information masking.
- Isolated real Telegram demonstration.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| Backend | FastAPI |
| Frontend | Jinja2, HTML, CSS |
| Database | SQLite |
| Authentication | Argon2 |
| PDF processing | PyMuPDF |
| OCR | Tesseract |
| Excel processing | openpyxl |
| Semantic embeddings | all-MiniLM-L6-v2 |
| Keyword retrieval | BM25 |
| Messaging | Telegram Bot API |
| Notifications | SMTP |
| Testing | pytest |
| Legacy environment | Docker |

## 4. Repository Structure

    freight-hold-assistant/
    ├── src/
    │   ├── agents/
    │   ├── ingestion/
    │   ├── privacy/
    │   ├── retrieval/
    │   ├── services/
    │   ├── static/
    │   ├── templates/
    │   ├── config.py
    │   ├── database.py
    │   └── main.py
    ├── tests/
    ├── docs/
    ├── prompts/
    ├── .env.example
    ├── .gitignore
    ├── requirements.txt
    ├── pytest.ini
    └── README.md

## 5. Installation

### Prerequisites

- Python 3.12
- Conda or equivalent Python environment
- Git
- Tesseract OCR
- Docker for the supplied legacy simulator
- Authorized access to the supplied dataset for
  full investigation functionality

### Environment Setup

    conda create -n freight python=3.12 -y
    conda activate freight
    python -m pip install -r requirements.txt

Install Tesseract:

    conda install -c conda-forge tesseract -y

Create the local environment configuration:

    copy .env.example .env

Configure the source directory, database location,
Telegram settings and SMTP settings.

Generate a secure session secret:

    python -c "import secrets; print(secrets.token_hex(32))"

Insert the generated value into the local .env file.

Never commit the completed .env file.

### Initialize User Accounts

    python -m src.setup_users

Create strong passwords for the administrator,
operations reviewer and supervisor accounts.

### Start the Dashboard

    python -m uvicorn src.main:app --host 127.0.0.1 --port 8000

Open:

http://127.0.0.1:8000

## 6. Local Data Preparation

The authorized dataset must be stored outside
the public repository.

Configure SOURCE_DIR to point to its location.

Run the relevant ingestion modules:

    python -m src.ingestion.inventory
    python -m src.ingestion.document_index
    python -m src.ingestion.evidence_linker

Additional invoice and OCR linking modules are
available under src/ingestion.

Review and approve eligible procedure pages:

    python -m src.retrieval.review

Review historical case passages:

    python -m src.retrieval.case_review

The local sentence embedding model must be
downloaded before offline semantic retrieval.

The public repository does not include confidential
documents, approved passage files or private indexes.

## 7. Telegram Integration

The simulator supports local development and
testing without contacting external customers.

Start the supplied legacy simulator separately.

Start the Telegram polling worker:

    python -m src.services.telegram_worker

Incoming inquiries undergo intent classification,
customer ownership verification and evidence checks.

Eligible replies are drafted for staff review.

After approval, deliver the selected ticket:

    python -m src.services.delivery TICKET_ID

Replace TICKET_ID with the approved ticket number.

Real Telegram mode requires separate configuration,
an authorized demo account, an isolated database
and synthetic shipment records.

Private retrieval services are disabled in
real Telegram demo mode.

## 8. Email Review Reminders

Run the reminder worker:

    python -m src.services.reminder_worker --once

The worker identifies overdue pending reviews
and sends reminders to the assigned reviewer
and supervisor through the configured SMTP service.

The default review threshold is 120 minutes.

## 9. User Roles

| Role | Responsibility |
|---|---|
| Administrator | User and customer-link administration |
| Operations | Assigned ticket review and approval |
| Supervisor | Oversight and specialized investigations |

Administrators cannot approve customer replies.

Customer ownership must be verified before
shipment-specific information is disclosed.

## 10. Automated Testing

The original development repository achieved
236 passing automated tests.

The public repository achieved 211 passing tests
without access to the private dataset.

For an isolated Windows test run:

    python -c "import os,secrets,subprocess; os.environ.update(SESSION_SECRET=secrets.token_hex(32),SOURCE_DIR='./data/no-private-source',DATABASE_PATH='./data/public_test.db',TELEGRAM_MODE='simulator',DEMO_MODE='0'); raise SystemExit(subprocess.call(['python','-m','pytest','-q']))"

Private dataset-dependent tests are retained
only in the local development repository.

## 11. Evaluation Summary

| Metric | Result |
|---|---:|
| Development tests | 236 passed |
| Public tests | 211 passed |
| Public test execution time | 4.34 seconds |
| Shipments evaluated | 100 |
| D&D reconciliation coverage | 90% |
| Semantic retrieval Top-1 | 4/4 |
| Keyword retrieval Top-1 | 1/4 |
| Known dependency vulnerabilities at audit | 0 |

These measurements describe the evaluated
prototype and do not guarantee production accuracy.

## 12. Privacy and Security

The prototype implements personal information
masking, role-based access control, password hashing,
CSRF protection, customer ownership checks,
audit logging and restricted document screening.

Confidential source files, credentials, databases,
raw OCR content and private retrieval indexes
are excluded from the public repository.

The implementation is informed by Malaysian
personal data protection requirements.

It is not a certification of PDPA compliance.

## 13. Assumptions and Limitations

- The investigation scenario date is 20 November 2026.
- Source records may be incomplete or inconsistent.
- Candidate document links require verification.
- Carrier identification and day-count conventions
  require independent operational validation.
- Delay responsibility requires verified evidence.
- OCR extraction may contain errors.
- Personal information masking is not exhaustive.
- Reply generation is deterministic rather than
  powered by an integrated generative LLM.
- Retrieval evaluation uses a limited sample.
- Production-scale concurrent load testing
  remains outstanding.
- The real Telegram demonstration is restricted
  to synthetic records and an authorized account.

## 14. Technical Documentation

- [Evaluation](docs/evaluation.md)
- [Cost and Performance](docs/cost-and-performance.md)
- [Security and Privacy](docs/security-and-privacy.md)
- [Architecture](docs/architecture.md)
- [Improvement Plan](docs/improvement-plan.md)
- [Agent Instructions](prompts/agent-instructions.md)

## Time saved and next steps

The recorded prototype workflow took 7 minutes 22 seconds from draft to delivery, including review and demonstration pauses. Against an assumed 15-minute manual investigation, that interval is 7 minutes 38 seconds shorter (51%). Intake and draft preparation fall outside the recorded interval. A matched end-to-end timing study is still needed. [Timing and cost assumptions](docs/cost-and-performance.md)

Operations staff should record the event time, evidence reference and responsible party when a hold changes. Start with permit holds and audit a sample before automating attribution. This would let reviewers distinguish time spent waiting for approval from time spent waiting for documentation. [Improvement plan](docs/improvement-plan.md)

## AI assistance

OpenAI Codex assisted with final packaging, synthetic workflow verification, citation metadata, documentation and video generation. The prototype itself uses local retrieval and deterministic reply generation.

## 15. License

This project is distributed under the MIT License.

The license applies to the original project code,
not the confidential lecturer-provided dataset
or third-party materials.