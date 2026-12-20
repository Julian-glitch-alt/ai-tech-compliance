---
doc_id: SDL
title: Secure Development Lifecycle
date: 2026-04-12
last_reviewed: 2026-04-12
scope: Kestrel Cloud product engineering
---
## §1 Purpose and scope
The purpose of this document is to explain the rules Kestrel Cloud, Inc. applies to secure development in the Kestrel Cloud product engineering.

All staff and contractors who access the platform codebase are in scope. Exceptions must be requested in writing from the Engineering Manager and are recorded in the exception register maintained by the Engineering team.

## §2 Design review and threat modelling
The Engineering team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Engineering Manager before deployment.

Every change to the platform codebase has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

The Engineering Manager owns this document and reviews it at least once every twelve months, or sooner when a material change is made to the platform codebase.

## §3 Coding standards and review
Configuration for the platform codebase is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Changes to the platform codebase are tracked in the code review system from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

After deployment, the change owner confirms that monitoring in the code review system shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Metrics for this process are collected in the code review system and reviewed monthly by the Engineering Manager. Trends that indicate drift from the documented practice are escalated to the Engineering team lead for follow-up.

## §4 Security testing
Emergency changes may be deployed to restore service, but must be documented in the code review system within one business day and reviewed by the Engineering team at its next weekly meeting.

Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Engineering Manager or a delegate before deployment.

The Engineering Manager answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff confirm that they have read and understood this document when they join and again at each annual review. The Engineering team keeps the confirmation records for three years.

## §5 Release readiness
Staff can raise a concern about how this document is applied with the Engineering Manager or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Engineering Manager drafts the change, the Engineering team reviews it, and the approved version is announced in the monthly company update.

The Engineering Manager approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

Records produced under this document are stored in the code review system and retained according to the Data Retention Policy. Access to the records is limited to the Engineering team and to internal audit on request.
