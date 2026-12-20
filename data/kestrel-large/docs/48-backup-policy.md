---
doc_id: BACKUP-POL
title: Backup Policy
date: 2026-06-10
last_reviewed: 2026-06-10
scope: Kestrel Cloud production platform
---
## §1 Purpose and scope
This policy sets out how Kestrel Cloud, Inc. handles backups for the Kestrel Cloud production platform.

It applies to all employees, contractors, and third parties who work with the production platform on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the Platform Engineering team policy index.

## §2 What is backed up
Restore tests for the production platform are performed each quarter in an isolated environment. The Platform Engineering team records the restore time, the data verified, and any issues found in the backup console.

Restore access is restricted to the Platform Engineering team and requires a second approver for production restores. Each restore is recorded in the backup console with the ticket reference and the data verified.

Backup encryption keys are managed by the cloud key-management service and rotated annually. Access to restore tooling is limited to named engineers in the Platform Engineering team.

The Platform Engineering Lead maintains this document. A scheduled review takes place each year, and the Platform Engineering Lead updates it whenever the production platform changes in a way that affects the described practice.

## §3 Backup schedule
Backup retention follows the Data Retention Policy. The Platform Engineering Lead confirms each quarter that the configured lifecycle rules match the policy and that expired backups are removed on schedule.

Backups of the production platform are taken daily and stored in a separate cloud account with restricted access. Backup jobs are monitored in the backup console and failures raise an alert to the on-call engineer.

The Platform Engineering team records the scope of each backup set, including which databases and object stores are covered and how often each is copied. Changes to the scope follow the change management process.

The Platform Engineering team reviews the effectiveness of this practice each quarter using the metrics recorded in the the backup console dashboard. Findings are discussed at the quarterly review meeting and any corrective action is tracked to completion.

## §4 Encryption and access
The Platform Engineering Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Platform Engineering Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Platform Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Everyone in scope completes awareness training covering this document during onboarding and refreshes it every twelve months. Completion is tracked by the Platform Engineering team in the learning management system.

## §5 Restore testing
Changes to this document follow the policy change process: the Platform Engineering Lead drafts the change, the Platform Engineering team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud production platform, the Platform Engineering Lead checks within thirty days whether this document needs to be updated to cover it.

The Platform Engineering team keeps a short summary of this document for onboarding sessions. The summary points to the full text and does not replace it.

The Platform Engineering Lead approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

Supporting evidence is kept in the backup console for three years unless the Data Retention Policy requires a longer period. Access is granted on a need-to-know basis and reviewed during the quarterly access review.
