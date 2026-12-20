---
doc_id: NET-POL
title: Network Security Policy
date: 2026-06-12
last_reviewed: 2026-06-12
scope: Kestrel Cloud production network
---
## §1 Purpose and scope
This policy sets out how Kestrel Cloud, Inc. handles network security for the Kestrel Cloud production network.

It applies to all employees, contractors, and third parties who work with the production network on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the Platform Engineering team policy index.

## §2 Network segmentation
Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Platform Engineering Lead or a delegate before deployment.

Configuration for the production network is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Every change to the production network has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

Responsibility for keeping this document current sits with the Platform Engineering Lead. The Platform Engineering Lead reviews the content every twelve months and after any significant change to the production network.

## §3 Remote access
After deployment, the change owner confirms that monitoring in the network console shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

Emergency changes may be deployed to restore service, but must be documented in the network console within one business day and reviewed by the Platform Engineering team at its next weekly meeting.

The Platform Engineering team reviews the effectiveness of this practice each quarter using the metrics recorded in the the network console dashboard. Findings are discussed at the quarterly review meeting and any corrective action is tracked to completion.

## §4 Firewall rules
Changes to the production network are tracked in the network console from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

The Platform Engineering team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Platform Engineering Lead before deployment.

The Platform Engineering Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

The Platform Engineering team provides briefing material for this document to new joiners in their first two weeks. Annual refresher training is assigned to all in-scope staff and tracked through the training register.

## §5 Monitoring and review
Staff can raise a concern about how this document is applied with the Platform Engineering Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Platform Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Platform Engineering Lead drafts the change, the Platform Engineering team reviews it, and the approved version is announced in the monthly company update.

The Platform Engineering Lead approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

Records produced under this document are stored in the network console and retained according to the Data Retention Policy. Access to the records is limited to the Platform Engineering team and to internal audit on request.
