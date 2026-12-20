---
doc_id: SCA-PROC
title: Software Composition Analysis Procedure
date: 2026-07-18
last_reviewed: 2026-07-18
scope: Kestrel Cloud application dependencies
---
## §1 Purpose and scope
This policy sets out how Kestrel Cloud, Inc. handles dependency scanning for the Kestrel Cloud application dependencies.

The document covers the application dependencies and the people who operate or support it, including contractors and temporary staff. Where another Kestrel Cloud policy sets a more specific rule, that policy applies.

## §2 Scanning in the build pipeline
Configuration for the application dependencies is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Changes to the application dependencies are tracked in the build pipeline from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

Emergency changes may be deployed to restore service, but must be documented in the build pipeline within one business day and reviewed by the Engineering team at its next weekly meeting.

The Engineering Manager owns this document and reviews it at least once every twelve months, or sooner when a material change is made to the application dependencies.

## §3 Severity thresholds
The Engineering team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Engineering Manager before deployment.

Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Engineering Manager or a delegate before deployment.

Metrics for this process are collected in the build pipeline and reviewed monthly by the Engineering Manager. Trends that indicate drift from the documented practice are escalated to the Engineering team lead for follow-up.

## §4 Remediation
Every change to the application dependencies has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

After deployment, the change owner confirms that monitoring in the build pipeline shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

The Engineering Manager answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

The Engineering team provides briefing material for this document to new joiners in their first two weeks. Annual refresher training is assigned to all in-scope staff and tracked through the training register.

## §5 Exceptions
Staff can raise a concern about how this document is applied with the Engineering Manager or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Engineering Manager drafts the change, the Engineering team reviews it, and the approved version is announced in the monthly company update.

The Engineering Manager approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

Records produced under this document are stored in the build pipeline and retained according to the Data Retention Policy. Access to the records is limited to the Engineering team and to internal audit on request.
