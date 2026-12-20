---
doc_id: SECRETS
title: Secrets Management Standard
date: 2026-07-06
last_reviewed: 2026-07-06
scope: Kestrel Cloud production and corporate systems
---
## §1 Purpose and scope
This document describes how Kestrel Cloud, Inc. manages secrets management across the Kestrel Cloud production and corporate systems.

All staff and contractors who access the production systems are in scope. Exceptions must be requested in writing from the Security Lead and are recorded in the exception register maintained by the Security team.

## §2 What counts as a secret
After deployment, the change owner confirms that monitoring in the secrets manager shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Changes to the production systems are tracked in the secrets manager from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Security Lead or a delegate before deployment.

The Security Lead maintains this document. A scheduled review takes place each year, and the Security Lead updates it whenever the production systems changes in a way that affects the described practice.

## §3 Storage and access
Every change to the production systems has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

The Security team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Security Lead before deployment.

Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

The Security team reviews the effectiveness of this practice each quarter using the metrics recorded in the the secrets manager dashboard. Findings are discussed at the quarterly review meeting and any corrective action is tracked to completion.

## §4 Rotation
Emergency changes may be deployed to restore service, but must be documented in the secrets manager within one business day and reviewed by the Security team at its next weekly meeting.

Configuration for the production systems is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

The Security Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

The Security team provides briefing material for this document to new joiners in their first two weeks. Annual refresher training is assigned to all in-scope staff and tracked through the training register.

## §5 Leak response
Staff can raise a concern about how this document is applied with the Security Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Security team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Security Lead drafts the change, the Security team reviews it, and the approved version is announced in the monthly company update.

The Security Lead approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

The Security team keeps records in the secrets manager so that an auditor can reconstruct who did what and when. Retention follows the Data Retention Policy and access is restricted to authorised staff.
