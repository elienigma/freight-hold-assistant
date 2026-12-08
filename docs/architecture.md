# System Architecture

## 1. Architecture Overview

Freight Hold Assistant implements a modular,
privacy-aware logistics investigation architecture.

The system separates data ingestion, privacy
screening, investigation, knowledge retrieval,
human approval and external communication.

## 2. System Architecture Diagram

```mermaid
flowchart TD

    subgraph DATA["Local Data Sources"]
        A1["Legacy CSV and TXT"]
        A2["Excel Operations Tracker"]
        A3["PDF Documents and Emails"]
        A4["Company Procedures"]
        A5["Historical Cases"]
    end

    subgraph INGESTION["Data Ingestion"]
        B1["Legacy Data Parser"]
        B2["Excel Extraction"]
        B3["PDF Extraction and Local OCR"]
        B4["Procedure and Case Registry"]
        B5["Evidence Linker"]
    end

    subgraph PRIVACY["Privacy and Evidence Controls"]
        C1["Restricted Document Screening"]
        C2["Personal Information Masking"]
        C3["Evidence and Passage Review"]
    end

    subgraph KNOWLEDGE["Local Knowledge Services"]
        D1["Shipment Repository"]
        D2["Approved Procedure Retrieval"]
        D3["Historical Case Retrieval"]
        D4["BM25 Keyword Baseline"]
        D5["Document Evidence Index"]
    end

    subgraph AGENTS["Investigation and Agent Layer"]
        E1["Intent Triage Agent"]
        E2["Customer Ownership Verification"]
        E3["Shipment Hold Investigation"]
        E4["D&D Calculation Engine"]
        E5["Document Discrepancy Engine"]
        E6["Evidence-Grounded Reply Agent"]
        E7["Manual Review Fallback"]
    end

    subgraph APPLICATION["Application Layer"]
        F1["FastAPI Backend"]
        F2["Staff Dashboard"]
        F3["Role-Based Staff Chatbot"]
        F4["Human Review and Approval"]
        F5["SQLite Ticket and Audit Database"]
    end

    subgraph COMMUNICATION["Communication Layer"]
        G1["Telegram Customer"]
        G2["Telegram Polling Worker"]
        G3["Approved Message Delivery"]
        G4["Review Reminder Worker"]
        G5["SMTP Email Service"]
    end

    A1 --> B1
    A2 --> B2
    A3 --> B3
    A4 --> B4
    A5 --> B4

    B1 --> D1
    B2 --> D1
    B3 --> C1
    B4 --> C1

    C1 --> C2
    C2 --> C3
    C3 --> B5
    C3 --> D2
    C3 --> D3
    C3 --> D4
    B5 --> D5

    G1 --> G2
    G2 --> E1
    E1 --> E2
    E1 --> E7

    D1 --> E2
    E2 --> E3
    E2 --> E4
    E2 --> E5
    E2 --> E7

    D1 --> E3
    D1 --> E4
    D5 --> E5
    D2 --> E6

    E3 --> E6
    E4 --> E7
    E5 --> E7

    E6 --> F5
    E7 --> F5

    F1 --> F2
    F1 --> F3
    F2 --> F4
    F4 --> F5

    D2 --> F3
    D3 --> F3
    E4 --> F3
    E5 --> F3

    F5 --> G3
    G3 --> G1

    F5 --> G4
    G4 --> G5
```

## 3. Customer Communication Workflow

```mermaid
flowchart TD
    A["Customer Telegram Inquiry"] --> B["Intent and Reference Triage"]
    B --> C{"Valid Unique Reference?"}
    C -->|No| M["Manual Review"]
    C -->|Yes| D{"Customer Ownership Verified?"}
    D -->|No| M
    D -->|Yes| E{"Inquiry Type"}

    E -->|Shipment Status| F["Investigate Shipment Evidence"]
    E -->|D&D| G["Calculate and Reconcile Charges"]
    E -->|Document Discrepancy| H["Compare Document Evidence"]

    G --> M
    H --> M

    F --> I{"Sufficient Eligible Evidence?"}
    I -->|No| M
    I -->|Yes| J["Generate Cautious Draft"]

    J --> K["Pending Human Review"]
    K --> L{"Reviewer Decision"}
    L -->|Reject| N["Rejected Ticket"]
    L -->|Approve| O["Validate Ownership and Delivery State"]
    O --> P["Send Approved Telegram Reply"]
    P --> Q["Record Delivery Confirmation"]

    K --> R{"Review Overdue?"}
    R -->|Yes| S["Send Email Reminder"]
```

## 4. Deployment Architecture

The application runs locally using FastAPI,
SQLite, local OCR and local semantic embeddings.

The supplied legacy environment runs separately
through Docker.

The Telegram simulator and SMTP test service
support local development and testing.

The real Telegram demonstration uses a separate
database, synthetic shipment repository and
authorized demonstration chat.

Private retrieval services are disabled in
real Telegram demonstration mode.

## 5. Data Storage

SQLite stores user accounts, verified customer
links, tickets, approval states, audit events
and persistent processing offsets.

Original shipment documents and private
retrieval artifacts remain outside the public
source repository.

## 6. Security Boundaries

- External customer messages are untrusted.
- Shipment ownership is checked before disclosure.
- Retrieved documents are treated as evidence.
- Sensitive content requires privacy screening.
- Customer delivery requires human approval.
- Delivery states prevent repeated sending.
- Real Telegram demonstrations use synthetic data.

## 7. Architectural Limitations

The implemented agents use deterministic rules,
structured outputs and semantic retrieval.

The prototype does not currently execute
generative LLM prompts.

Privacy screening is not exhaustive, and
candidate evidence associations require review.

The diagrams represent the logical architecture.
They do not imply that every processing stage
has been independently security-certified.

Production deployment requires additional
security, scalability and operational validation.
