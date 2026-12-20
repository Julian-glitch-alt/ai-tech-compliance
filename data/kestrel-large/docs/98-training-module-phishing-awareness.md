---
doc_id: TRN-PHISH
title: Training Module: Phishing Awareness
date: 2026-11-08
last_reviewed: 2026-11-08
scope: Kestrel Cloud staff
---
## §1 Learning objectives
This document describes how Kestrel Cloud, Inc. manages recognising phishing across the Kestrel Cloud staff.

All staff and contractors who access the training programme are in scope. Exceptions must be requested in writing from the Security Lead and are recorded in the exception register maintained by the Security team.

## §2 Common phishing signs
Configuration for the training programme is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Changes to the training programme are tracked in the learning management system from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

Every change to the training programme has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

The Security Lead owns this document and reviews it at least once every twelve months, or sooner when a material change is made to the training programme.

## §3 Reporting a suspicious message
Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

After deployment, the change owner confirms that monitoring in the learning management system shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Security Lead or a delegate before deployment.

Metrics for this process are collected in the learning management system and reviewed monthly by the Security Lead. Trends that indicate drift from the documented practice are escalated to the Security team lead for follow-up.

## §4 If you clicked
Emergency changes may be deployed to restore service, but must be documented in the learning management system within one business day and reviewed by the Security team at its next weekly meeting.

The Security team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Security Lead before deployment.

The Security Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

The Security team provides briefing material for this document to new joiners in their first two weeks. Annual refresher training is assigned to all in-scope staff and tracked through the training register.

## §5 Annual refresher
Staff can raise a concern about how this document is applied with the Security Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Security team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Security Lead drafts the change, the Security team reviews it, and the approved version is announced in the monthly company update.

The Security Lead approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

Records produced under this document are stored in the learning management system and retained according to the Data Retention Policy. Access to the records is limited to the Security team and to internal audit on request.
