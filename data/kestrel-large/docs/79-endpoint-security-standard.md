---
doc_id: ENDPOINT
title: Endpoint Security Standard
date: 2026-05-16
last_reviewed: 2026-05-16
scope: Kestrel Cloud laptops and workstations
---
## §1 Purpose and scope
This document describes how Kestrel Cloud, Inc. manages endpoint protection across the Kestrel Cloud laptops and workstations.

All staff and contractors who access the company laptops are in scope. Exceptions must be requested in writing from the IT Manager and are recorded in the exception register maintained by the IT team.

## §2 Baseline configuration
Changes to the company laptops are tracked in the device management platform from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

Configuration for the company laptops is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

The IT Manager maintains this document. A scheduled review takes place each year, and the IT Manager updates it whenever the company laptops changes in a way that affects the described practice.

## §3 Disk encryption
Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the IT Manager or a delegate before deployment.

The IT team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the IT Manager before deployment.

After deployment, the change owner confirms that monitoring in the device management platform shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

The IT team reviews the effectiveness of this practice each quarter using the metrics recorded in the the device management platform dashboard. Findings are discussed at the quarterly review meeting and any corrective action is tracked to completion.

## §4 Malware protection
Emergency changes may be deployed to restore service, but must be documented in the device management platform within one business day and reviewed by the IT team at its next weekly meeting.

Every change to the company laptops has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

The IT Manager answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff confirm that they have read and understood this document when they join and again at each annual review. The IT team keeps the confirmation records for three years.

## §5 Compliance checks
Staff can raise a concern about how this document is applied with the IT Manager or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The IT team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the IT Manager drafts the change, the IT team reviews it, and the approved version is announced in the monthly company update.

The IT Manager approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

Supporting evidence is kept in the device management platform for three years unless the Data Retention Policy requires a longer period. Access is granted on a need-to-know basis and reviewed during the quarterly access review.
