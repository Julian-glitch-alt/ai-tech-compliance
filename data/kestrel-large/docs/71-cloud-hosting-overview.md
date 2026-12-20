---
doc_id: CLOUD-OV
title: Cloud Hosting Overview
date: 2026-01-25
last_reviewed: 2026-01-25
scope: Kestrel Cloud production hosting
---
## §1 Purpose and scope
This document describes how Kestrel Cloud, Inc. manages cloud hosting across the Kestrel Cloud production hosting.

All staff and contractors who access the production hosting are in scope. Exceptions must be requested in writing from the Platform Engineering Lead and are recorded in the exception register maintained by the Platform Engineering team.

## §2 Regions and availability zones
Configuration for the production hosting is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

The Platform Engineering team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Platform Engineering Lead before deployment.

After deployment, the change owner confirms that monitoring in the cloud console shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

The Platform Engineering Lead owns this document and reviews it at least once every twelve months, or sooner when a material change is made to the production hosting.

## §3 Shared responsibility
Every change to the production hosting has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

Emergency changes may be deployed to restore service, but must be documented in the cloud console within one business day and reviewed by the Platform Engineering team at its next weekly meeting.

Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Platform Engineering Lead or a delegate before deployment.

The Platform Engineering team reviews the effectiveness of this practice each quarter using the metrics recorded in the the cloud console dashboard. Findings are discussed at the quarterly review meeting and any corrective action is tracked to completion.

## §4 Account structure
Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

Changes to the production hosting are tracked in the cloud console from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

The Platform Engineering Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

The Platform Engineering team provides briefing material for this document to new joiners in their first two weeks. Annual refresher training is assigned to all in-scope staff and tracked through the training register.

## §5 Review
Staff can raise a concern about how this document is applied with the Platform Engineering Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Platform Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Platform Engineering Lead drafts the change, the Platform Engineering team reviews it, and the approved version is announced in the monthly company update.

The Platform Engineering Lead approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

Records produced under this document are stored in the cloud console and retained according to the Data Retention Policy. Access to the records is limited to the Platform Engineering team and to internal audit on request.
