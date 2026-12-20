---
doc_id: SLA-OVERVIEW
title: Service Level Overview
date: 2026-08-28
last_reviewed: 2026-08-28
scope: Kestrel Cloud core platform
---
## §1 Overview
Kestrel Cloud, Inc. maintains this document to define responsibilities and working practice for service levels within the Kestrel Cloud core platform.

It applies to all employees, contractors, and third parties who work with the core platform on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the Customer Success team policy index.

## §2 Availability target
Emergency changes may be deployed to restore service, but must be documented in the status page within one business day and reviewed by the Customer Success team at its next weekly meeting.

Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

Configuration for the core platform is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Responsibility for keeping this document current sits with the Customer Success Lead. The Customer Success Lead reviews the content every twelve months and after any significant change to the core platform.

## §3 Support response times
Every change to the core platform has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

The Customer Success team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Customer Success Lead before deployment.

Changes to the core platform are tracked in the status page from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

The Customer Success team reviews the effectiveness of this practice each quarter using the metrics recorded in the the status page dashboard. Findings are discussed at the quarterly review meeting and any corrective action is tracked to completion.

## §4 Maintenance windows
After deployment, the change owner confirms that monitoring in the status page shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Customer Success Lead or a delegate before deployment.

The Customer Success Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff confirm that they have read and understood this document when they join and again at each annual review. The Customer Success team keeps the confirmation records for three years.

## §5 Where contractual terms live
Staff can raise a concern about how this document is applied with the Customer Success Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Customer Success team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Customer Success Lead drafts the change, the Customer Success team reviews it, and the approved version is announced in the monthly company update.

The Customer Success Lead approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

Supporting evidence is kept in the status page for three years unless the Data Retention Policy requires a longer period. Access is granted on a need-to-know basis and reviewed during the quarterly access review.
