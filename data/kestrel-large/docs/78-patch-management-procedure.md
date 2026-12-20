---
doc_id: PATCH-PROC
title: Patch Management Procedure
date: 2026-05-05
last_reviewed: 2026-05-05
scope: Kestrel Cloud servers and managed services
---
## §1 Purpose and scope
Kestrel Cloud, Inc. maintains this document to define responsibilities and working practice for patching within the Kestrel Cloud servers and managed services.

It applies to all employees, contractors, and third parties who work with the production servers on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the Platform Engineering team policy index.

## §2 Patch sources and cadence
Every change to the production servers has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

After deployment, the change owner confirms that monitoring in the patch tracker shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Configuration for the production servers is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

The Platform Engineering Lead maintains this document. A scheduled review takes place each year, and the Platform Engineering Lead updates it whenever the production servers changes in a way that affects the described practice.

## §3 Testing patches
Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Platform Engineering Lead or a delegate before deployment.

The Platform Engineering team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Platform Engineering Lead before deployment.

Changes to the production servers are tracked in the patch tracker from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

Metrics for this process are collected in the patch tracker and reviewed monthly by the Platform Engineering Lead. Trends that indicate drift from the documented practice are escalated to the Platform Engineering team lead for follow-up.

## §4 Deployment windows
Emergency changes may be deployed to restore service, but must be documented in the patch tracker within one business day and reviewed by the Platform Engineering team at its next weekly meeting.

Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

The Platform Engineering Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Everyone in scope completes awareness training covering this document during onboarding and refreshes it every twelve months. Completion is tracked by the Platform Engineering team in the learning management system.

## §5 Verification and exceptions
Staff can raise a concern about how this document is applied with the Platform Engineering Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Platform Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Platform Engineering Lead drafts the change, the Platform Engineering team reviews it, and the approved version is announced in the monthly company update.

Requests to deviate from this document go to the Platform Engineering Lead through the service desk. Approved exceptions are logged, reviewed each quarter by the Platform Engineering team, and revoked when the associated risk is removed.

The Platform Engineering team keeps records in the patch tracker so that an auditor can reconstruct who did what and when. Retention follows the Data Retention Policy and access is restricted to authorised staff.
