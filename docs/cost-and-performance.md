# Cost and Performance Analysis

## 1. Processing Architecture

The prototype performs document extraction,
OCR, semantic embedding generation, retrieval
and deterministic calculations locally.

The implemented stack includes:

- Python and FastAPI
- SQLite
- Tesseract OCR
- PyMuPDF
- Sentence Transformers
- all-MiniLM-L6-v2
- BM25
- Telegram Bot API
- Local SMTP test service

## 2. AI Inference Cost

No paid generative language model API is used
in the current implementation.

| Component | Paid API cost |
|---|---:|
| Local semantic embeddings | RM0 |
| Local OCR | RM0 |
| Deterministic calculations | RM0 |
| Deterministic reply generation | RM0 |
| Total paid AI API cost per inquiry | RM0 |

This excludes hardware, electricity, internet,
maintenance and human review costs.

## 3. Daily API Cost Projection

| Daily inquiries | Paid AI API cost |
|---|---:|
| 100 | RM0 |
| 500 | RM0 |
| 1000 | RM0 |

These are API-cost projections, not measured
throughput or total operating costs.

## 4. Future Generative AI Cost Model

If a paid language model is introduced:

Cost per inquiry =
(input tokens / 1000000 x input token price)
+
(output tokens / 1000000 x output token price)
+
embedding and retry costs.

Daily cost =
average cost per inquiry x daily inquiries.

Actual token consumption and provider pricing
must be measured before deployment.

## 5. Measured Performance

| Measurement | Observed result |
|---|---:|
| Development regression tests | 236 passed |
| Public regression tests | 211 passed |
| Public test execution time | 4.34 seconds |
| Real Telegram delivery confirmation | 1 second |
| Demonstrated draft-to-delivery workflow | 442 seconds |

The demonstrated workflow includes human review
and manual demonstration delays.

The recorded duration is not an isolated
measurement of AI inference latency.

## 6. Illustrative Time-Saving Projection

Assumptions for a future controlled study:

- Manual investigation: 15 minutes.
- Assisted investigation and review: 5 minutes.
- Potential saving: 10 minutes per inquiry.

| Daily inquiries | Potential time saved |
|---|---:|
| 20 | 200 minutes |
| 50 | 500 minutes |
| 100 | 1000 minutes |

Illustrative reduction: 66.7%.

These figures are hypothetical planning estimates,
not experimentally verified time savings.

## 7. Load and Scalability

Existing controls include SQLite WAL mode,
persistent Telegram polling offsets,
message deduplication and delivery state tracking.

Local embedding retrieval reduces dependence
on external AI services.

Potential production improvements include:

- Persistent distributed task queues.
- PostgreSQL migration.
- Background OCR workers.
- Request rate limiting.
- Retrieval caching.
- Monitoring and alerting.
- Controlled retry and recovery policies.
- Concurrent workload benchmarking.

Production throughput has not been established.

## 8. Conclusion

The prototype avoids paid AI inference charges
through local processing and deterministic logic.

Actual operational savings and production capacity
require controlled benchmarking and measurement.