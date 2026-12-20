---
doc_id: LOG-DICT
title: Logging Data Dictionary
date: 2026-02-14
last_reviewed: 2026-02-14
scope: Kestrel Cloud production logs
---
## §1 Purpose and scope
Kestrel Cloud, Inc. maintains this document to define responsibilities and working practice for log fields within the Kestrel Cloud production logs.

It applies to all employees, contractors, and third parties who work with the production logs on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the Platform Engineering team policy index.

## §2 Common fields
Configuration for the production logs is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

Emergency changes may be deployed to restore service, but must be documented in the observability platform within one business day and reviewed by the Platform Engineering team at its next weekly meeting.

The Platform Engineering Lead owns this document and reviews it at least once every twelve months, or sooner when a material change is made to the production logs.

## §3 Service fields
The Platform Engineering team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Platform Engineering Lead before deployment.

Every change to the production logs has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

After deployment, the change owner confirms that monitoring in the observability platform shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

The Platform Engineering team reviews the effectiveness of this practice each quarter using the metrics recorded in the the observability platform dashboard. Findings are discussed at the quarterly review meeting and any corrective action is tracked to completion.

## §4 Access and retention
Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Platform Engineering Lead or a delegate before deployment.

Changes to the production logs are tracked in the observability platform from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

The Platform Engineering Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff confirm that they have read and understood this document when they join and again at each annual review. The Platform Engineering team keeps the confirmation records for three years.

## §5 Change control
Staff can raise a concern about how this document is applied with the Platform Engineering Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Platform Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Platform Engineering Lead drafts the change, the Platform Engineering team reviews it, and the approved version is announced in the monthly company update.

Requests to deviate from this document go to the Platform Engineering Lead through the service desk. Approved exceptions are logged, reviewed each quarter by the Platform Engineering team, and revoked when the associated risk is removed.

The Platform Engineering team keeps records in the observability platform so that an auditor can reconstruct who did what and when. Retention follows the Data Retention Policy and access is restricted to authorised staff.
