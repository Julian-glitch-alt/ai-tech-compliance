---
doc_id: ADR-002
title: Architecture Decision Record: Workspace Isolation
date: 2026-03-14
last_reviewed: 2026-03-14
scope: Kestrel Cloud core platform
---
## §1 Context
The purpose of this document is to explain the rules Kestrel Cloud, Inc. applies to workspace isolation in the Kestrel Cloud core platform.

It applies to all employees, contractors, and third parties who work with the core platform on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the Platform Engineering team policy index.

## §2 Decision
Restore access is restricted to the Platform Engineering team and requires a second approver for production restores. Each restore is recorded in the architecture repository with the ticket reference and the data verified.

Backup retention follows the Data Retention Policy. The Platform Engineering Lead confirms each quarter that the configured lifecycle rules match the policy and that expired backups are removed on schedule.

Restore tests for the core platform are performed each quarter in an isolated environment. The Platform Engineering team records the restore time, the data verified, and any issues found in the architecture repository.

The Platform Engineering Lead owns this document and reviews it at least once every twelve months, or sooner when a material change is made to the core platform.

## §3 Consequences
The Platform Engineering team records the scope of each backup set, including which databases and object stores are covered and how often each is copied. Changes to the scope follow the change management process.

Backup encryption keys are managed by the cloud key-management service and rotated annually. Access to restore tooling is limited to named engineers in the Platform Engineering team.

Backups of the core platform are taken daily and stored in a separate cloud account with restricted access. Backup jobs are monitored in the architecture repository and failures raise an alert to the on-call engineer.

Each quarter the Platform Engineering team checks a sample of records in the architecture repository to confirm the described steps were followed. Gaps are recorded as findings, assigned to an owner, and reported to the Security Steering Committee.

## §4 Alternatives considered
The Platform Engineering Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Platform Engineering Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Platform Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Staff confirm that they have read and understood this document when they join and again at each annual review. The Platform Engineering team keeps the confirmation records for three years.

## §5 Review
Changes to this document follow the policy change process: the Platform Engineering Lead drafts the change, the Platform Engineering team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud core platform, the Platform Engineering Lead checks within thirty days whether this document needs to be updated to cover it.

The Platform Engineering team keeps a short summary of this document for onboarding sessions. The summary points to the full text and does not replace it.

Requests to deviate from this document go to the Platform Engineering Lead through the service desk. Approved exceptions are logged, reviewed each quarter by the Platform Engineering team, and revoked when the associated risk is removed.

Records produced under this document are stored in the architecture repository and retained according to the Data Retention Policy. Access to the records is limited to the Platform Engineering team and to internal audit on request.
