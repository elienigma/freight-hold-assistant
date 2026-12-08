# Security, Privacy and Data Protection

## 1. Purpose

The Freight Hold Assistant processes logistics
information to support shipment investigations,
charge calculations and customer communication.

Personal and commercially sensitive information
must be protected throughout the processing lifecycle.

## 2. Data Classification

| Data category | Classification | Handling |
|---|---|---|
| Shipment references | Confidential | Ownership verification |
| Customer information | Confidential | Restricted access |
| Contact information | Personal | Mask before AI processing |
| Identity documents | Highly restricted | Exclude from retrieval |
| Commercial invoices | Confidential | Local processing |
| Carrier tariffs | Commercial | Authorized processing |
| Company procedures | Internal | Approved retrieval |
| Historical cases | Confidential | Screened passages only |
| Authentication secrets | Highly restricted | Environment configuration |

## 3. Data Flow and Privacy Controls

1. Authorized local files are inventoried.
2. Structured records and documents are extracted.
3. Scanned documents undergo local OCR.
4. Restricted documents are identified and excluded.
5. Candidate evidence links are generated.
6. Eligible text is screened and masked.
7. Approved passages enter local retrieval.
8. Investigation results are prepared for review.
9. Customer ownership is verified.
10. Human-approved replies may be delivered.

Raw identity documents and original images must
not be submitted to external AI services.

## 4. Personal Information Masking

The privacy gateway supports detection of:

- Email addresses.
- Malaysian identification number patterns.
- Malaysian mobile telephone numbers.
- Labelled passport information.
- Configured known personal entities.
- Selected sensitive structured fields.

Masking is performed before eligible content
is passed to retrieval or response processing.

Regular-expression detection is not exhaustive.

Unrecognized names, addresses and OCR-corrupted
identifiers may require additional manual review.

## 5. Role-Based Access Control

| Permission | Admin | Operations | Supervisor |
|---|---|---|---|
| Customer registration | Yes | No | No |
| Assigned ticket access | No | Yes | Yes |
| All-ticket oversight | No | No | Yes |
| Customer reply approval | No | Yes | Yes |
| Procedure chatbot | No | Yes | Yes |
| Specialized investigations | No | Restricted | Yes |

The system uses Argon2 password hashing,
session-based authentication and CSRF protection.

Real Telegram demo mode disables access to
private knowledge services.

## 6. Customer Ownership Verification

Telegram chat identifiers must be linked to
authorized customer accounts.

Shipment ownership is checked before generating
shipment-specific customer responses.

Unauthorized and ambiguous requests are routed
to manual review without shipment disclosure.

Ownership is checked again before delivery.

## 7. Human Approval and Auditability

Customer responses cannot be sent directly
from the draft-generation stage.

Authorized reviewers must approve eligible drafts.

The application records ticket creation,
approval, rejection, delivery initiation and
delivery confirmation events.

Duplicate message processing and repeated
delivery attempts are restricted.

Uncertain delivery outcomes require manual
reconciliation rather than automatic resending.

## 8. Prompt Injection and Unsafe Requests

The prototype identifies selected malicious
or restricted request patterns.

Requests involving identity documents,
credential disclosure, instruction overrides
or unauthorized access are restricted.

Retrieved documents are treated as evidence,
not trusted executable instructions.

Pattern-based detection does not provide
complete protection against prompt injection.

## 9. Data Protection Impact Assessment

### Processing Purpose

Support logistics investigations and authorized
customer communication.

### Necessity and Proportionality

Only information relevant to the investigation
should be extracted, retrieved or disclosed.

Local processing reduces unnecessary transfers
to external AI service providers.

### Risk Assessment

| Risk | Potential impact | Mitigation | Residual risk |
|---|---|---|---|
| Unauthorized shipment access | High | Ownership and RBAC checks | Medium |
| Personal data leakage | High | Masking and screening | Medium |
| OCR misclassification | High | Restricted document checks | Medium |
| Incorrect financial calculation | High | Deterministic arithmetic and review | Medium |
| Unsupported customer claims | High | Evidence checks and approval | Medium |
| Duplicate delivery | Medium | Persistent delivery states | Low |
| Credential exposure | High | Local environment files | Medium |
| External messaging transfer | High | Synthetic-only real demo | Medium |
| Service interruption | Medium | Persistent processing state | Medium |

Residual risk ratings are qualitative assessments,
not independently validated security measurements.

## 10. Malaysian PDPA Considerations

The design considers the following principles:

- General processing limitations.
- Notice and choice.
- Disclosure restrictions.
- Security safeguards.
- Retention limitations.
- Data integrity.
- Access and correction.

Production deployment requires organizational
approval, appropriate notices, lawful processing
arrangements and legal compliance review.

## 11. Cross-Border Processing

The real Telegram Bot API is an external service.

The prototype restricts real Telegram demonstrations
to synthetic shipment information and an authorized
demo account.

Production use requires assessment of external
service providers, transfer arrangements,
retention policies and contractual safeguards.

## 12. Retention and Deletion

Proposed production retention policy:

| Data | Proposed retention |
|---|---|
| Temporary OCR working files | Delete after processing |
| Temporary retrieval artifacts | Rebuild or delete when obsolete |
| Rejected draft content | 30 days |
| Operational ticket records | 12 months |
| Security audit records | 12 months |

Retention periods require organizational
and legal approval.

Automated retention enforcement and deletion
verification remain future improvements.

## 13. Incident Response

Proposed incident response procedure:

1. Restrict affected accounts and services.
2. Preserve relevant security evidence.
3. Identify affected records and individuals.
4. Rotate compromised credentials.
5. Investigate the disclosure or incident.
6. Notify responsible organizational personnel.
7. Assess applicable regulatory notification duties.
8. Implement corrective measures.
9. Document the incident and recovery.

## 14. Security Verification

The development suite achieved 236 passing tests.

The public suite achieved 211 passing tests.

Dedicated real-demo security tests cover
configuration validation, authorized chat
restrictions, synthetic repository isolation
and selected masking behavior.

The installed dependency audit reported
no known vulnerabilities at the time of testing.

These results do not constitute comprehensive
penetration testing or regulatory certification.

## 15. Outstanding Improvements

- Login and API rate limiting.
- Comprehensive personal entity detection.
- Automated retention and deletion enforcement.
- Production HTTPS deployment.
- Stronger session revocation controls.
- Independent security testing.
- Encrypted production storage.
- Comprehensive breach-response exercises.
- Formal data protection impact assessment approval.