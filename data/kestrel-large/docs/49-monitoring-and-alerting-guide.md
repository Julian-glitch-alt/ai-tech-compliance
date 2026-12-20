---
doc_id: MON-GUIDE
title: Monitoring and Alerting Guide
date: 2026-07-10
last_reviewed: 2026-07-10
scope: Kestrel Cloud production services
---
## §1 Purpose and scope
Kestrel Cloud, Inc. maintains this document to define responsibilities and working practice for service monitoring within the Kestrel Cloud production services.

The document covers the production services and the people who operate or support it, including contractors and temporary staff. Where another Kestrel Cloud policy sets a more specific rule, that policy applies.

## §2 Dashboards and metrics
Log records for the production services include the event time, the service, the acting account, and the outcome. Personal data is kept out of log messages unless a specific operational need is documented and approved by the Platform Engineering Lead.

Time stamps across production services components are synchronised to a common time source so that events from different services can be correlated during investigations.

Access to the observability platform is restricted to authorised engineering and security staff. Queries that read sensitive fields are logged and reviewed by the Platform Engineering Lead each month.

The Platform Engineering Lead maintains this document. A scheduled review takes place each year, and the Platform Engineering Lead updates it whenever the production services changes in a way that affects the described practice.

## §3 Alert routing
Events from the production services are sent to the observability platform for central collection. The Platform Engineering team uses the collected events for troubleshooting, capacity planning, and security monitoring.

Alert rules in the observability platform route high-severity events to the on-call engineer. The Platform Engineering Lead reviews alert tuning each quarter to reduce noise while keeping detection coverage.

Retention periods for logs follow the Data Retention Policy. The Platform Engineering team confirms each quarter that the configured retention in the observability platform matches the policy.

The Platform Engineering team reviews the effectiveness of this practice each quarter using the metrics recorded in the the observability platform dashboard. Findings are discussed at the quarterly review meeting and any corrective action is tracked to completion.

## §4 Synthetic checks
The Platform Engineering Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Platform Engineering Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Platform Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Staff confirm that they have read and understood this document when they join and again at each annual review. The Platform Engineering team keeps the confirmation records for three years.

## §5 Review and tuning
Changes to this document follow the policy change process: the Platform Engineering Lead drafts the change, the Platform Engineering team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud production services, the Platform Engineering Lead checks within thirty days whether this document needs to be updated to cover it.

The Platform Engineering team keeps a short summary of this document for onboarding sessions. The summary points to the full text and does not replace it.

The Platform Engineering Lead approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

Supporting evidence is kept in the observability platform for three years unless the Data Retention Policy requires a longer period. Access is granted on a need-to-know basis and reviewed during the quarterly access review.
