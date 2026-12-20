---
doc_id: LOG-STD
title: Logging and Monitoring Standard
date: 2026-07-02
last_reviewed: 2026-07-02
scope: Kestrel Cloud production environment
---
## §1 Purpose and scope
This policy sets out how Kestrel Cloud, Inc. handles logging and monitoring for the Kestrel Cloud production environment.

All staff and contractors who access the production environment are in scope. Exceptions must be requested in writing from the Security Lead and are recorded in the exception register maintained by the Security team.

## §2 Event collection
Events from the production environment are sent to the observability platform for central collection. The Security team uses the collected events for troubleshooting, capacity planning, and security monitoring.

Time stamps across production environment components are synchronised to a common time source so that events from different services can be correlated during investigations.

Alert rules in the observability platform route high-severity events to the on-call engineer. The Security Lead reviews alert tuning each quarter to reduce noise while keeping detection coverage.

The Security Lead maintains this document. A scheduled review takes place each year, and the Security Lead updates it whenever the production environment changes in a way that affects the described practice.

## §3 Alerting and response
Access to the observability platform is restricted to authorised engineering and security staff. Queries that read sensitive fields are logged and reviewed by the Security Lead each month.

Retention periods for logs follow the Data Retention Policy. The Security team confirms each quarter that the configured retention in the observability platform matches the policy.

Log records for the production environment include the event time, the service, the acting account, and the outcome. Personal data is kept out of log messages unless a specific operational need is documented and approved by the Security Lead.

Each quarter the Security team checks a sample of records in the observability platform to confirm the described steps were followed. Gaps are recorded as findings, assigned to an owner, and reported to the Security Steering Committee.

## §4 Access to logs
The Security Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Security Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Security team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

The Security team provides briefing material for this document to new joiners in their first two weeks. Annual refresher training is assigned to all in-scope staff and tracked through the training register.

## §5 Retention and review
Changes to this document follow the policy change process: the Security Lead drafts the change, the Security team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud production environment, the Security Lead checks within thirty days whether this document needs to be updated to cover it.

The Security team keeps a short summary of this document for onboarding sessions. The summary points to the full text and does not replace it.

Any exception to this document must be requested in writing, approved by the Security Lead, and reviewed at the next quarterly Security team meeting. Exceptions are time-limited and are closed when the underlying reason no longer applies.

Supporting evidence is kept in the observability platform for three years unless the Data Retention Policy requires a longer period. Access is granted on a need-to-know basis and reviewed during the quarterly access review.
