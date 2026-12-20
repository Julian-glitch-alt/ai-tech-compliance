---
doc_id: DR-TEST-2026
title: Disaster Recovery Test Report 2026
date: 2026-06-20
last_reviewed: 2026-06-20
scope: Kestrel Cloud core platform
---
## §1 Scope of the exercise
Kestrel Cloud, Inc. maintains this document to define responsibilities and working practice for the 2026 recovery exercise within the Kestrel Cloud core platform.

It applies to all employees, contractors, and third parties who work with the production platform on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the Platform Engineering team policy index.

## §2 Scenarios tested
The Platform Engineering team records the scope of each backup set, including which databases and object stores are covered and how often each is copied. Changes to the scope follow the change management process.

Restore tests for the production platform are performed each quarter in an isolated environment. The Platform Engineering team records the restore time, the data verified, and any issues found in the operations tracker.

Backup encryption keys are managed by the cloud key-management service and rotated annually. Access to restore tooling is limited to named engineers in the Platform Engineering team.

Responsibility for keeping this document current sits with the Platform Engineering Lead. The Platform Engineering Lead reviews the content every twelve months and after any significant change to the production platform.

## §3 Results
Backups of the production platform are taken daily and stored in a separate cloud account with restricted access. Backup jobs are monitored in the operations tracker and failures raise an alert to the on-call engineer.

Restore access is restricted to the Platform Engineering team and requires a second approver for production restores. Each restore is recorded in the operations tracker with the ticket reference and the data verified.

Backup retention follows the Data Retention Policy. The Platform Engineering Lead confirms each quarter that the configured lifecycle rules match the policy and that expired backups are removed on schedule.

Each quarter the Platform Engineering team checks a sample of records in the operations tracker to confirm the described steps were followed. Gaps are recorded as findings, assigned to an owner, and reported to the Security Steering Committee.

## §4 Observations
The Platform Engineering Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Platform Engineering Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Platform Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Staff confirm that they have read and understood this document when they join and again at each annual review. The Platform Engineering team keeps the confirmation records for three years.

## §5 Actions
Changes to this document follow the policy change process: the Platform Engineering Lead drafts the change, the Platform Engineering team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud core platform, the Platform Engineering Lead checks within thirty days whether this document needs to be updated to cover it.

The Platform Engineering team keeps a short summary of this document for onboarding sessions. The summary points to the full text and does not replace it.

Any exception to this document must be requested in writing, approved by the Platform Engineering Lead, and reviewed at the next quarterly Platform Engineering team meeting. Exceptions are time-limited and are closed when the underlying reason no longer applies.

The Platform Engineering team keeps records in the operations tracker so that an auditor can reconstruct who did what and when. Retention follows the Data Retention Policy and access is restricted to authorised staff.
