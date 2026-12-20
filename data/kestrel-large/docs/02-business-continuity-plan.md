---
doc_id: BCP
title: Business Continuity Plan
date: 2026-01-20
last_reviewed: 2026-01-20
scope: Kestrel Cloud corporate and production operations
---
## §1 Purpose and scope
The purpose of this document is to explain the rules Kestrel Cloud, Inc. applies to business continuity in the Kestrel Cloud corporate and production operations.

It applies to all employees, contractors, and third parties who work with the Kestrel Cloud services on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the Operations team policy index.

## §2 Critical services and dependencies
Configuration for the Kestrel Cloud services is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Changes to the Kestrel Cloud services are tracked in the continuity register from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

The Operations team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Chief Operating Officer before deployment.

Responsibility for keeping this document current sits with the Chief Operating Officer. The Chief Operating Officer reviews the content every twelve months and after any significant change to the Kestrel Cloud services.

## §3 Continuity arrangements
Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Chief Operating Officer or a delegate before deployment.

Emergency changes may be deployed to restore service, but must be documented in the continuity register within one business day and reviewed by the Operations team at its next weekly meeting.

The Operations team reviews the effectiveness of this practice each quarter using the metrics recorded in the the continuity register dashboard. Findings are discussed at the quarterly review meeting and any corrective action is tracked to completion.

## §4 Communication during disruption
After deployment, the change owner confirms that monitoring in the continuity register shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Every change to the Kestrel Cloud services has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

The Chief Operating Officer answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

The Operations team provides briefing material for this document to new joiners in their first two weeks. Annual refresher training is assigned to all in-scope staff and tracked through the training register.

## §5 Testing and review
Staff can raise a concern about how this document is applied with the Chief Operating Officer or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Operations team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Chief Operating Officer drafts the change, the Operations team reviews it, and the approved version is announced in the monthly company update.

Any exception to this document must be requested in writing, approved by the Chief Operating Officer, and reviewed at the next quarterly Operations team meeting. Exceptions are time-limited and are closed when the underlying reason no longer applies.

The Operations team keeps records in the continuity register so that an auditor can reconstruct who did what and when. Retention follows the Data Retention Policy and access is restricted to authorised staff.
