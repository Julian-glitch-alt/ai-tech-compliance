---
doc_id: OSS-POL
title: Open Source Software Policy
date: 2026-07-25
last_reviewed: 2026-07-25
scope: Kestrel Cloud engineering
---
## §1 Purpose and scope
The purpose of this document is to explain the rules Kestrel Cloud, Inc. applies to open source use in the Kestrel Cloud engineering.

The document covers the codebase and the people who operate or support it, including contractors and temporary staff. Where another Kestrel Cloud policy sets a more specific rule, that policy applies.

## §2 Approved licences
Configuration for the codebase is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Engineering Manager or a delegate before deployment.

Emergency changes may be deployed to restore service, but must be documented in the code review system within one business day and reviewed by the Engineering team at its next weekly meeting.

The Engineering Manager owns this document and reviews it at least once every twelve months, or sooner when a material change is made to the codebase.

## §3 Adding a dependency
Changes to the codebase are tracked in the code review system from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

After deployment, the change owner confirms that monitoring in the code review system shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

Metrics for this process are collected in the code review system and reviewed monthly by the Engineering Manager. Trends that indicate drift from the documented practice are escalated to the Engineering team lead for follow-up.

## §4 Contributing to open source
Every change to the codebase has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

The Engineering team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Engineering Manager before deployment.

The Engineering Manager answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Everyone in scope completes awareness training covering this document during onboarding and refreshes it every twelve months. Completion is tracked by the Engineering team in the learning management system.

## §5 Records
Staff can raise a concern about how this document is applied with the Engineering Manager or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Engineering Manager drafts the change, the Engineering team reviews it, and the approved version is announced in the monthly company update.

Requests to deviate from this document go to the Engineering Manager through the service desk. Approved exceptions are logged, reviewed each quarter by the Engineering team, and revoked when the associated risk is removed.

The Engineering team keeps records in the code review system so that an auditor can reconstruct who did what and when. Retention follows the Data Retention Policy and access is restricted to authorised staff.
