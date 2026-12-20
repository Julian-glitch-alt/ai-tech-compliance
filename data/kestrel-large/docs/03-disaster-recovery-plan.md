---
doc_id: DR-PLAN
title: Disaster Recovery Plan
date: 2026-03-05
last_reviewed: 2026-03-05
scope: Kestrel Cloud production environment in the European Union
---
## §1 Purpose and scope
Kestrel Cloud, Inc. maintains this document to define responsibilities and working practice for disaster recovery within the Kestrel Cloud production environment in the European Union.

All staff and contractors who access the production platform are in scope. Exceptions must be requested in writing from the Platform Engineering Lead and are recorded in the exception register maintained by the Platform Engineering team.

## §2 Recovery objectives
The Platform Engineering team records the scope of each backup set, including which databases and object stores are covered and how often each is copied. Changes to the scope follow the change management process.

Backups of the production platform are taken daily and stored in a separate cloud account with restricted access. Backup jobs are monitored in the operations tracker and failures raise an alert to the on-call engineer.

Restore tests for the production platform are performed each quarter in an isolated environment. The Platform Engineering team records the restore time, the data verified, and any issues found in the operations tracker.

The Platform Engineering Lead maintains this document. A scheduled review takes place each year, and the Platform Engineering Lead updates it whenever the production platform changes in a way that affects the described practice.

## §3 Backup and restore arrangements
Backup retention follows the Data Retention Policy. The Platform Engineering Lead confirms each quarter that the configured lifecycle rules match the policy and that expired backups are removed on schedule.

Restore access is restricted to the Platform Engineering team and requires a second approver for production restores. Each restore is recorded in the operations tracker with the ticket reference and the data verified.

Backup encryption keys are managed by the cloud key-management service and rotated annually. Access to restore tooling is limited to named engineers in the Platform Engineering team.

Metrics for this process are collected in the operations tracker and reviewed monthly by the Platform Engineering Lead. Trends that indicate drift from the documented practice are escalated to the Platform Engineering team lead for follow-up.

## §4 Failover procedure
The Platform Engineering Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Platform Engineering Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Platform Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

The Platform Engineering team provides briefing material for this document to new joiners in their first two weeks. Annual refresher training is assigned to all in-scope staff and tracked through the training register.

## §5 Testing and maintenance
Changes to this document follow the policy change process: the Platform Engineering Lead drafts the change, the Platform Engineering team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud production environment in the European Union, the Platform Engineering Lead checks within thirty days whether this document needs to be updated to cover it.

The Platform Engineering team keeps a short summary of this document for onboarding sessions. The summary points to the full text and does not replace it.

Requests to deviate from this document go to the Platform Engineering Lead through the service desk. Approved exceptions are logged, reviewed each quarter by the Platform Engineering team, and revoked when the associated risk is removed.

The Platform Engineering team keeps records in the operations tracker so that an auditor can reconstruct who did what and when. Retention follows the Data Retention Policy and access is restricted to authorised staff.
