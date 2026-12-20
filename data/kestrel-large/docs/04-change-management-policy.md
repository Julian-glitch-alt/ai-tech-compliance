---
doc_id: CHG-POL
title: Change Management Policy
date: 2026-02-18
last_reviewed: 2026-02-18
scope: Kestrel Cloud production and corporate systems
---
## §1 Purpose and scope
Kestrel Cloud, Inc. maintains this document to define responsibilities and working practice for change management within the Kestrel Cloud production and corporate systems.

All staff and contractors who access the production platform are in scope. Exceptions must be requested in writing from the Engineering Manager and are recorded in the exception register maintained by the Engineering team.

## §2 Change categories
The Engineering team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Engineering Manager before deployment.

Configuration for the production platform is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Engineering Manager or a delegate before deployment.

Responsibility for keeping this document current sits with the Engineering Manager. The Engineering Manager reviews the content every twelve months and after any significant change to the production platform.

## §3 Approval and separation of duties
Every change to the production platform has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

Emergency changes may be deployed to restore service, but must be documented in the change tracker within one business day and reviewed by the Engineering team at its next weekly meeting.

The Engineering team reviews the effectiveness of this practice each quarter using the metrics recorded in the the change tracker dashboard. Findings are discussed at the quarterly review meeting and any corrective action is tracked to completion.

## §4 Emergency changes
After deployment, the change owner confirms that monitoring in the change tracker shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Changes to the production platform are tracked in the change tracker from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

The Engineering Manager answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Everyone in scope completes awareness training covering this document during onboarding and refreshes it every twelve months. Completion is tracked by the Engineering team in the learning management system.

## §5 Post-change verification
Staff can raise a concern about how this document is applied with the Engineering Manager or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Engineering Manager drafts the change, the Engineering team reviews it, and the approved version is announced in the monthly company update.

Any exception to this document must be requested in writing, approved by the Engineering Manager, and reviewed at the next quarterly Engineering team meeting. Exceptions are time-limited and are closed when the underlying reason no longer applies.

Supporting evidence is kept in the change tracker for three years unless the Data Retention Policy requires a longer period. Access is granted on a need-to-know basis and reviewed during the quarterly access review.
