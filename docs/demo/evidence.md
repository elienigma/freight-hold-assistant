# Browser demonstration evidence

The recording follows one synthetic import, IM999999, through the running application. The customer chat and mailbox are local capture views. The operations screens are the FastAPI application with a temporary SQLite database, a synthetic shipment and a one-page synthetic procedure. Browser automation operates the reviewer account. The MP4 condenses the recording to one minute.

## Customer inquiry and evidence

The customer's message enters the Telegram update handler. The linked shipment has a pending permit and no confirmed customs clearance. Those records support the draft's cautious wording about the cause.

![Synthetic customer message in the local chat console](evidence/01-intake.png)

![Ticket evidence showing customs, permit and current procedure sources](evidence/02-evidence.png)

## Review and delivery

The ticket editor exposes the draft for review. The recording advances the ticket age by three hours to exercise the reminder. The captured email points the reviewer to the ticket. Approval is recorded before the delivery service writes the reply to the local customer inbox.

![Editable draft and approval control](evidence/03-review.png)

![Captured overdue review email](evidence/04-reminder.png)

![Approved ticket awaiting delivery](evidence/05-approved.png)

![Approved reply received in the synthetic customer inbox](evidence/06-delivered.png)

## Procedure lookup

The staff chatbot uses the isolated demo retrieval engine. Opening its citation exercises the application's source viewer against the registered, approved synthetic page. The one-document example illustrates citation navigation. The retrieval comparison is in the [evaluation report](../evaluation.md).

![Staff chatbot answer with procedure citation expanded](evidence/07-chatbot.png)

![Page opened from the procedure citation](evidence/08-source.png)

## Ownership and privacy

An unlinked sender asks the same question. The second ticket goes to manual review without a shipment reference or supporting evidence. A separate check runs synthetic free text and a structured contact field through the privacy gateway. Only the masked results appear on screen.

![Unlinked customer ticket routed to manual review](evidence/09-handover.png)

![Actual masking and validation output for synthetic inputs](evidence/10-privacy.png)

## Supporting records

- [System architecture and data flows](../architecture.md)
- [Privacy, access controls and remaining risks](../security-and-privacy.md)
- [Masked verification log, including earlier real Telegram and reminder checks](../verification-log.md)
- [Evaluation, test scope and error analysis](../evaluation.md)
- [Costs, timing and load assumptions](../cost-and-performance.md)
