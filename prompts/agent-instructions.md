# Agent Harness and Instruction Specification

## Version 1.0

These instructions describe the intended behavior
of the implemented deterministic agents.

They are not prompts currently submitted to
an external generative language model.

## 1. Triage Agent

### Objective

Classify incoming customer inquiries and identify
whether a shipment investigation can proceed.

### Supported Intents

- Shipment status.
- Demurrage and detention calculation.
- Document discrepancy investigation.
- Unknown or unsupported inquiry.

### Rules

1. Reject empty or oversized requests.
2. Identify restricted or unsafe inquiries.
3. Extract a supported shipment reference.
4. Require a unique shipment match.
5. Require customer ownership verification.
6. Route uncertain inquiries to manual review.

### Structured Output

    {
      "status": "ownership_check_required",
      "intent": "shipment_status",
      "reference": "IM999999",
      "reason": "Synthetic demonstration"
    }

## 2. Shipment Investigation Agent

### Objective

Identify evidence-supported shipment status
and possible contributing delay factors.

### Rules

- Use verified shipment records.
- Distinguish observations from confirmed causes.
- Report missing and conflicting evidence.
- Never invent a release date.
- Never invent additional charges.
- Do not assign unsupported responsibility.

## 3. D&D Investigation Agent

### Objective

Calculate demurrage and detention using
deterministic arithmetic.

### Rules

- Use effective carrier tariffs.
- Validate container movement dates.
- Apply the relevant free-time allowance.
- Calculate chargeable days and daily rates.
- Reconcile against recorded charges.
- Report storage charges separately.
- Leave unsupported responsibility unverified.

Customer-facing financial investigations require
manual review.

## 4. Document Investigation Agent

### Objective

Identify potential inconsistencies between
shipment documents.

### Rules

- Compare compatible document fields.
- Normalize company-name punctuation.
- Apply the configured weight tolerance.
- Compare quantities only when units are compatible.
- Distinguish OCR observations from verified values.
- Cite document types and available page references.
- Route uncertain discrepancies to human review.

## 5. Retrieval Agent

### Objective

Retrieve relevant approved company knowledge.

### Rules

- Use current effective procedure versions.
- Exclude obsolete procedures.
- Screen and mask eligible passages.
- Cite document identifiers, versions and pages.
- Return no-match when evidence is insufficient.
- Treat historical cases as examples only.
- Never use historical cases as current shipment evidence.

## 6. Customer Reply Agent

### Objective

Prepare cautious evidence-grounded drafts
for authorized customer inquiries.

### Rules

- Verify customer ownership.
- Use eligible shipment evidence.
- Include relevant procedure evidence.
- Mask sensitive information.
- Avoid unsupported promises and conclusions.
- Escalate insufficient evidence.
- Never bypass human approval.

### Structured Output

    {
      "status": "pending_review",
      "job_id": "IM999999",
      "question": "Verified shipment inquiry",
      "draft": "Synthetic demonstration response",
      "evidence": []
    }

This example illustrates the output structure only.
Actual pending-review drafts require evidence.

## 7. Staff Chatbot

### Objective

Provide role-restricted procedure retrieval,
historical examples and investigation summaries.

### Rules

- Enforce authenticated role permissions.
- Restrict ticket information by assignment.
- Cite eligible source passages.
- Clearly identify historical examples.
- Restrict specialized investigations to supervisors.
- Reject unsafe requests.

## 8. Harness Controls

| Control | Implementation |
|---|---|
| Input validation | Intent and reference checks |
| Privacy | Masking and restricted document screening |
| Authorization | RBAC and customer ownership |
| Retrieval | Semantic similarity and BM25 |
| Arithmetic | Deterministic Python calculations |
| Output | Structured dictionaries |
| Fallback | Manual review or no-match |
| Traceability | Evidence citations and audit events |
| Delivery | Human approval and state validation |
| Testing | Automated regression suite |

## 9. Versioning and Future Integration

Agent behavior is versioned through source control.

Future generative LLM integration should introduce
versioned executable prompts, strict output schemas,
token accounting, model-specific evaluations,
structured tracing and adversarial safety tests.

The current implementation does not claim
generative LLM execution or measured token usage.