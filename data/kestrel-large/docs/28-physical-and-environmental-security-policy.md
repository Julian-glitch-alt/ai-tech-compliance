---
doc_id: PHYS-POL
title: Physical and Environmental Security Policy
date: 2026-02-25
last_reviewed: 2026-02-25
scope: Kestrel Cloud offices and cloud hosting
---
## §1 Purpose and scope
This document describes how Kestrel Cloud, Inc. manages physical security across the Kestrel Cloud offices and cloud hosting.

All staff and contractors who access the office and hosting facilities are in scope. Exceptions must be requested in writing from the Operations Manager and are recorded in the exception register maintained by the Operations team.

## §2 Office access
Changes to the office and hosting facilities are tracked in the facilities register from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

After deployment, the change owner confirms that monitoring in the facilities register shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Every change to the office and hosting facilities has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

The Operations Manager owns this document and reviews it at least once every twelve months, or sooner when a material change is made to the office and hosting facilities.

## §3 Visitor management
The Operations team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Operations Manager before deployment.

Emergency changes may be deployed to restore service, but must be documented in the facilities register within one business day and reviewed by the Operations team at its next weekly meeting.

Configuration for the office and hosting facilities is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Each quarter the Operations team checks a sample of records in the facilities register to confirm the described steps were followed. Gaps are recorded as findings, assigned to an owner, and reported to the Security Steering Committee.

## §4 Cloud hosting facilities
Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Operations Manager or a delegate before deployment.

The Operations Manager answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

The Operations team provides briefing material for this document to new joiners in their first two weeks. Annual refresher training is assigned to all in-scope staff and tracked through the training register.

## §5 Environmental controls
Staff can raise a concern about how this document is applied with the Operations Manager or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Operations team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Operations Manager drafts the change, the Operations team reviews it, and the approved version is announced in the monthly company update.

The Operations Manager approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

Supporting evidence is kept in the facilities register for three years unless the Data Retention Policy requires a longer period. Access is granted on a need-to-know basis and reviewed during the quarterly access review.
