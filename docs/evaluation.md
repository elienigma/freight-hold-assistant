# System Evaluation

## 1. Evaluation Overview

The Freight Hold Assistant prototype was evaluated
using the supplied local dataset, synthetic test
fixtures, automated regression tests and manual
end-to-end demonstrations.

Confidential source records are excluded from the
public repository.

## 2. Automated Testing

| Metric | Result |
|---|---:|
| Development tests passed | 236/236 |
| Public tests passed | 211/211 |
| Public test execution time | 4.34 seconds |
| Public test failures | 0 |
| Private tests excluded from public copy | 25 |
| Tests migrated to synthetic fixtures | 16 |
| Known dependency vulnerabilities at audit | 0 |

The public test suite was executed without access
to the private lecturer dataset.

## 3. Data Processing Evaluation

| Metric | Result |
|---|---:|
| Source files inventoried | 1262 |
| Shipment records | 100 |
| Container records | 167 |
| Charge records | 693 |
| Evidence documents indexed | 1049 |
| Candidate evidence links | 812 |
| Ambiguous evidence links | 16 |
| Unlinked evidence documents | 221 |
| Scanned PDFs processed | 195 |
| OCR pages processed | 221 |
| Restricted scanned documents identified | 44 |

Candidate evidence links require verification.
Linking success does not establish document
accuracy or customer ownership.

## 4. Demurrage and Detention Evaluation

| Metric | Result |
|---|---:|
| Shipments evaluated | 100 |
| Calculations reconciled | 90 |
| Insufficient evidence | 10 |
| Overall reconciliation coverage | 90% |

The calculation engine uses deterministic decimal
arithmetic and effective carrier tariff records.

The selected day-count convention reconciled
the available complete records. Independent
validation against unseen records remains necessary.

Responsibility attribution requires verified
delay periods and supporting evidence.

Unverified responsibility is explicitly reported
rather than assigned automatically.

## 5. Retrieval Evaluation

The semantic retrieval engine uses locally hosted
all-MiniLM-L6-v2 sentence embeddings.

BM25 provides the keyword retrieval baseline.

| Method | Top-1 | Top-3 |
|---|---:|---:|
| Semantic retrieval | 4/4 | 4/4 |
| Keyword retrieval | 1/4 | 3/4 |

Semantic retrieval achieved better results on
the initial four-question evaluation.

The sample is too small to establish general
retrieval accuracy.

Only approved current procedure passages are
eligible for procedure retrieval.

Historical cases are treated as examples,
not current policy or shipment evidence.

## 6. Functional Verification

| Scenario | Observed result |
|---|---|
| Real Telegram connectivity | Passed |
| Synthetic customer verification | Passed |
| Unauthorized customer restriction | Passed |
| Evidence-grounded draft creation | Passed |
| Human approval requirement | Passed |
| Real Telegram message delivery | Passed |
| Duplicate delivery prevention | Passed |
| Email reminder delivery | Passed |
| Duplicate reminder prevention | Passed |
| Role-based ticket access | Passed |
| Current procedure source access | Passed |
| Historical case source access | Passed |
| Real-demo private retrieval restriction | Passed |

## 7. Error Analysis

The principal limitations identified were:

- Missing shipment and document evidence.
- Ambiguous document-to-shipment associations.
- OCR extraction uncertainty.
- Unverified delay responsibility.
- Incomplete personal information detection.
- Dataset-dependent integration tests.
- Limited retrieval evaluation sample.

Uncertain customer investigations are routed
to manual review.

## 8. Evaluation Limitations

The prototype uses deterministic reply generation
combined with semantic retrieval rather than a
fully integrated generative language model.

Automated tests do not constitute comprehensive
penetration testing or PDPA compliance certification.

A comprehensive concurrent load test, independent
OCR accuracy assessment and controlled time-saving
study have not yet been completed.

The real Telegram demonstration uses isolated
synthetic records and an authorized demo account.

## 9. Conclusion

The evaluation demonstrates a functional prototype
supporting shipment investigation, deterministic
charge calculations, document comparison,
semantic retrieval and human-approved communication.

Further validation is required before production
deployment.