---
doc_id: TRN-DATA
title: Training Module: Handling Customer Data
date: 2026-11-02
last_reviewed: 2026-11-02
scope: Kestrel Cloud staff
---
## §1 Learning objectives
This document describes how Kestrel Cloud, Inc. manages handling customer data across the Kestrel Cloud staff.

All staff and contractors who access the training programme are in scope. Exceptions must be requested in writing from the Security and Privacy Lead and are recorded in the exception register maintained by the Security and Privacy team.

## §2 What counts as customer data
The Security and Privacy team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Security and Privacy Lead before deployment.

Changes to the training programme are tracked in the learning management system from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Security and Privacy Lead or a delegate before deployment.

The Security and Privacy Lead maintains this document. A scheduled review takes place each year, and the Security and Privacy Lead updates it whenever the training programme changes in a way that affects the described practice.

## §3 Everyday handling rules
Every change to the training programme has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

Configuration for the training programme is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Emergency changes may be deployed to restore service, but must be documented in the learning management system within one business day and reviewed by the Security and Privacy team at its next weekly meeting.

Metrics for this process are collected in the learning management system and reviewed monthly by the Security and Privacy Lead. Trends that indicate drift from the documented practice are escalated to the Security and Privacy team lead for follow-up.

## §4 AI tools and customer data
After deployment, the change owner confirms that monitoring in the learning management system shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

The Security and Privacy Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Everyone in scope completes awareness training covering this document during onboarding and refreshes it every twelve months. Completion is tracked by the Security and Privacy team in the learning management system.

## §5 Where to ask for help
Staff can raise a concern about how this document is applied with the Security and Privacy Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Security and Privacy team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Security and Privacy Lead drafts the change, the Security and Privacy team reviews it, and the approved version is announced in the monthly company update.

Any exception to this document must be requested in writing, approved by the Security and Privacy Lead, and reviewed at the next quarterly Security and Privacy team meeting. Exceptions are time-limited and are closed when the underlying reason no longer applies.

The Security and Privacy team keeps records in the learning management system so that an auditor can reconstruct who did what and when. Retention follows the Data Retention Policy and access is restricted to authorised staff.
